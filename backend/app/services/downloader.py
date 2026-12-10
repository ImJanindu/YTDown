"""Asynchronous yt-dlp download manager with real-time SSE progress and playlist orchestration."""

from __future__ import annotations

import asyncio
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncGenerator

import yt_dlp
from yt_dlp.utils import DownloadError

from app.config import (
    build_common_ytdlp_opts,
    ensure_download_dir,
    find_ffmpeg_dir,
    get_download_dir,
    sanitize_and_log_error,
)
from app.schemas.media import DownloadProgressEvent, DownloadRequest, SkippedItem
from app.services.url_detector import detect_youtube_url

WINDOWS_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class DownloadCancelledError(Exception):
    """Raised internally inside yt-dlp hooks when a user cancels a download."""


def sanitize_folder_name(name: str, fallback: str = "Playlist") -> str:
    cleaned = WINDOWS_INVALID_CHARS.sub(" ", name or "").strip(" .")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return (cleaned[:96].strip(" .")) or fallback


def _parse_quality_number(quality: str, default: int) -> int:
    match = re.search(r"(\d+)", quality)
    return int(match.group(1)) if match else default


@dataclass
class DownloadJob:
    job_id: str
    request: DownloadRequest
    latest_event: DownloadProgressEvent
    output_root: Path
    cancel_event: threading.Event = field(default_factory=threading.Event)
    subscribers: list[
        tuple[asyncio.AbstractEventLoop, asyncio.Queue[DownloadProgressEvent | None]]
    ] = field(default_factory=list)
    done: bool = False
    created_at: float = field(default_factory=time.time)


class DownloadManager:
    """Manages active and recent download jobs and broadcasts real-time SSE events."""

    def __init__(self) -> None:
        self._jobs: dict[str, DownloadJob] = {}

    def get_job(self, job_id: str) -> DownloadJob | None:
        return self._jobs.get(job_id)

    def _publish(self, job: DownloadJob, event: DownloadProgressEvent, mark_done: bool = False) -> None:
        job.latest_event = event
        if mark_done:
            job.done = True

        for loop, queue in list(job.subscribers):
            if loop.is_running():
                def _dispatch(
                    q: asyncio.Queue[DownloadProgressEvent | None] = queue,
                    ev: DownloadProgressEvent = event,
                    finished: bool = mark_done,
                ) -> None:
                    q.put_nowait(ev)
                    if finished:
                        q.put_nowait(None)

                try:
                    loop.call_soon_threadsafe(_dispatch)
                except RuntimeError:
                    pass

    def start_download(self, req: DownloadRequest) -> str:
        detected = detect_youtube_url(
            req.url,
            scope="playlist" if req.is_playlist else "single",
        )

        job_id = uuid.uuid4().hex[:12]
        initial_event = DownloadProgressEvent(
            job_id=job_id,
            status="queued",
            phase="Preparing download...",
            is_playlist=req.is_playlist or detected.is_playlist,
            media_kind=req.media_kind,
            playlist_title=req.title if (req.is_playlist or detected.is_playlist) else None,
            playlist_total=1,
            playlist_index=1,
            current_title=req.title or "Initializing...",
            percent=0.0,
            overall_percent=0.0,
        )

        job = DownloadJob(
            job_id=job_id,
            request=req,
            latest_event=initial_event,
            output_root=get_download_dir(),
        )
        self._jobs[job_id] = job
        self._prune_old_jobs()

        worker = threading.Thread(
            target=self._run_job_thread,
            args=(job, detected.normalized_url, detected.source_platform),
            daemon=True,
            name=f"ytdown-job-{job_id}",
        )
        worker.start()
        return job_id

    def cancel_job(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if not job:
            return False
        job.cancel_event.set()
        if not job.done:
            cancelled = job.latest_event.model_copy(
                update={
                    "status": "cancelled",
                    "phase": "Cancelling download...",
                    "speed_bytes_per_sec": None,
                    "eta_seconds": None,
                }
            )
            self._publish(job, cancelled, mark_done=False)
        return True

    async def subscribe(self, job_id: str) -> AsyncGenerator[DownloadProgressEvent, None]:
        job = self._jobs.get(job_id)
        if not job:
            return

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[DownloadProgressEvent | None] = asyncio.Queue()
        subscriber = (loop, queue)
        job.subscribers.append(subscriber)
        try:
            # Always send current snapshot immediately upon connecting
            yield job.latest_event
            if job.done:
                return

            while True:
                event = await queue.get()
                if event is None:
                    break
                yield event
        finally:
            if subscriber in job.subscribers:
                job.subscribers.remove(subscriber)

    def open_job_folder(self, job_id: str) -> str:
        job = self._jobs.get(job_id)
        if not job:
            raise FileNotFoundError("Download job not found.")

        target_file = job.latest_event.output_path
        target_dir = job.latest_event.output_dir or str(job.output_root)
        base_resolved = job.output_root.resolve()

        if target_file:
            file_path = Path(target_file).resolve()
            if file_path.exists() and (
                file_path == base_resolved or base_resolved in file_path.parents
            ):
                if sys.platform == "win32":
                    subprocess.Popen(["explorer", "/select,", str(file_path)])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", "-R", str(file_path)])
                else:
                    subprocess.Popen(["xdg-open", str(file_path.parent)])
                return str(file_path)

        dir_path = Path(target_dir).resolve()
        if not (dir_path == base_resolved or base_resolved in dir_path.parents):
            dir_path = base_resolved
        dir_path.mkdir(parents=True, exist_ok=True)

        if sys.platform == "win32":
            os.startfile(str(dir_path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(dir_path)])
        else:
            subprocess.Popen(["xdg-open", str(dir_path)])
        return str(dir_path)

    def _prune_old_jobs(self) -> None:
        if len(self._jobs) <= 40:
            return
        completed_ids = [
            jid
            for jid, job in sorted(self._jobs.items(), key=lambda kv: kv[1].created_at)
            if job.done
        ]
        for jid in completed_ids[: len(self._jobs) - 30]:
            self._jobs.pop(jid, None)

    def _build_ydl_options(
        self,
        req: DownloadRequest,
        output_template: str,
        ffmpeg_dir: str | None,
        progress_hook: Any,
        postprocessor_hook: Any,
    ) -> dict[str, Any]:
        opts: dict[str, Any] = {
            **build_common_ytdlp_opts(),
            "outtmpl": output_template,
            "noplaylist": True,
            "noprogress": True,
            "retries": 3,
            "fragment_retries": 3,
            "windowsfilenames": True,
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [postprocessor_hook],
        }
        if ffmpeg_dir:
            opts["ffmpeg_location"] = ffmpeg_dir

        if req.format_type == "audio":
            bitrate = _parse_quality_number(req.quality, default=320)
            if bitrate not in {128, 192, 256, 320}:
                bitrate = 320
            opts["format"] = "bestaudio/best"
            if ffmpeg_dir:
                opts["writethumbnail"] = True
                opts["postprocessors"] = [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": str(bitrate),
                    },
                    {"key": "FFmpegMetadata", "add_metadata": True},
                    {"key": "EmbedThumbnail", "already_have_thumbnail": False},
                ]
        else:
            height = _parse_quality_number(req.quality, default=1080)
            if ffmpeg_dir:
                opts["format"] = (
                    f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"best[height<={height}]/best"
                )
                opts["merge_output_format"] = "mp4"
            else:
                opts["format"] = f"best[height<={height}][ext=mp4]/best[height<={height}]/best"

        return opts

    def _cleanup_part_files(self, directory: Path) -> None:
        try:
            for part in directory.glob("*.part"):
                part.unlink(missing_ok=True)
            for ytdl in directory.glob("*.ytdl"):
                ytdl.unlink(missing_ok=True)
        except OSError:
            pass

    def _download_single_item(
        self,
        job: DownloadJob,
        item_url: str,
        item_title: str,
        output_dir: Path,
        filename_prefix: str,
        playlist_index: int,
        playlist_total: int,
        playlist_title: str | None,
        completed_so_far: int,
        failed_so_far: int,
        skipped_items: list[SkippedItem],
        ffmpeg_dir: str | None,
    ) -> Path | None:
        req = job.request
        is_playlist = job.latest_event.is_playlist
        outtmpl = str(output_dir / f"{filename_prefix}%(title).160B.%(ext)s")

        stream_index = 0
        completed_stream_bytes = 0
        last_emit_ts = 0.0
        captured_final_path: Path | None = None
        current_item_title = item_title

        def _compute_overall(item_pct: float) -> float:
            if not is_playlist or playlist_total <= 1:
                return round(min(100.0, max(0.0, item_pct)), 1)
            raw = (((playlist_index - 1) + (item_pct / 100.0)) / playlist_total) * 100.0
            return round(min(100.0, max(0.0, raw)), 1)

        def progress_hook(data: dict[str, Any]) -> None:
            nonlocal stream_index, completed_stream_bytes, last_emit_ts, captured_final_path, current_item_title

            if job.cancel_event.is_set():
                raise DownloadCancelledError("Download cancelled by user.")

            status = data.get("status")
            info_dict = data.get("info_dict") or {}
            detected_title = info_dict.get("track") or info_dict.get("title")
            if isinstance(detected_title, str) and detected_title.strip():
                current_item_title = detected_title.strip()

            if status == "downloading":
                now = time.monotonic()
                downloaded = int(data.get("downloaded_bytes") or 0)
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                total_int = int(total) if isinstance(total, (int, float)) and total > 0 else None

                raw_pct = (downloaded / total_int * 100.0) if total_int else 0.0
                raw_pct = min(100.0, max(0.0, raw_pct))

                if req.format_type == "audio":
                    item_pct = raw_pct * 0.88
                    phase = "Downloading audio stream..."
                else:
                    if stream_index == 0:
                        item_pct = raw_pct * 0.80
                        phase = "Downloading video stream..."
                    else:
                        item_pct = 80.0 + (raw_pct * 0.13)
                        phase = "Downloading audio stream..."

                # Throttle SSE updates smoothly (~10 Hz) unless near completion
                if now - last_emit_ts < 0.10 and raw_pct < 99.5:
                    return
                last_emit_ts = now

                speed = data.get("speed")
                speed_val = float(speed) if isinstance(speed, (int, float)) and speed > 0 else None
                eta = data.get("eta")
                eta_val = int(eta) if isinstance(eta, (int, float)) and eta >= 0 else None

                cumulative_downloaded = completed_stream_bytes + downloaded
                cumulative_total = (completed_stream_bytes + total_int) if total_int else None

                self._publish(
                    job,
                    DownloadProgressEvent(
                        job_id=job.job_id,
                        status="downloading",
                        phase=phase,
                        is_playlist=is_playlist,
                        media_kind=req.media_kind,
                        playlist_title=playlist_title,
                        playlist_total=playlist_total,
                        playlist_index=playlist_index,
                        current_title=current_item_title,
                        percent=round(item_pct, 1),
                        overall_percent=_compute_overall(item_pct),
                        downloaded_bytes=cumulative_downloaded,
                        total_bytes=cumulative_total,
                        speed_bytes_per_sec=speed_val,
                        eta_seconds=eta_val,
                        output_dir=str(output_dir),
                        completed_count=completed_so_far,
                        failed_count=failed_so_far,
                        skipped_items=list(skipped_items),
                    ),
                )

            elif status == "finished":
                finished_bytes = int(
                    data.get("total_bytes")
                    or data.get("downloaded_bytes")
                    or 0
                )
                completed_stream_bytes += finished_bytes
                stream_index += 1
                filename = data.get("filename")
                if isinstance(filename, str) and filename:
                    captured_final_path = Path(filename)

                next_pct = 88.0 if req.format_type == "audio" else (80.0 if stream_index == 1 else 93.0)
                phase = (
                    "Preparing audio conversion..."
                    if req.format_type == "audio"
                    else ("Fetching audio track..." if stream_index == 1 else "Preparing merge...")
                )
                self._publish(
                    job,
                    DownloadProgressEvent(
                        job_id=job.job_id,
                        status="processing" if (req.format_type == "audio" or stream_index >= 2) else "downloading",
                        phase=phase,
                        is_playlist=is_playlist,
                        media_kind=req.media_kind,
                        playlist_title=playlist_title,
                        playlist_total=playlist_total,
                        playlist_index=playlist_index,
                        current_title=current_item_title,
                        percent=round(next_pct, 1),
                        overall_percent=_compute_overall(next_pct),
                        downloaded_bytes=completed_stream_bytes,
                        total_bytes=completed_stream_bytes or None,
                        speed_bytes_per_sec=None,
                        eta_seconds=None,
                        output_dir=str(output_dir),
                        completed_count=completed_so_far,
                        failed_count=failed_so_far,
                        skipped_items=list(skipped_items),
                    ),
                )

        def postprocessor_hook(data: dict[str, Any]) -> None:
            nonlocal captured_final_path
            if job.cancel_event.is_set():
                raise DownloadCancelledError("Download cancelled by user.")

            pp_name = str(data.get("postprocessor") or "")
            pp_status = data.get("status")
            info_dict = data.get("info_dict") or {}
            filepath = info_dict.get("filepath") or info_dict.get("_filename")
            if isinstance(filepath, str) and filepath:
                captured_final_path = Path(filepath)

            if pp_status in {"started", "processing"}:
                if "ExtractAudio" in pp_name:
                    bitrate = _parse_quality_number(req.quality, default=320)
                    phase = f"Converting to MP3 ({bitrate} kbps)..."
                    item_pct = 93.0
                elif "EmbedThumbnail" in pp_name:
                    phase = "Embedding album artwork..."
                    item_pct = 97.0
                elif "Metadata" in pp_name:
                    phase = "Writing metadata tags..."
                    item_pct = 96.0
                else:
                    phase = "Merging video & audio streams..."
                    item_pct = 96.0

                self._publish(
                    job,
                    DownloadProgressEvent(
                        job_id=job.job_id,
                        status="processing",
                        phase=phase,
                        is_playlist=is_playlist,
                        media_kind=req.media_kind,
                        playlist_title=playlist_title,
                        playlist_total=playlist_total,
                        playlist_index=playlist_index,
                        current_title=current_item_title,
                        percent=item_pct,
                        overall_percent=_compute_overall(item_pct),
                        downloaded_bytes=completed_stream_bytes,
                        total_bytes=completed_stream_bytes or None,
                        speed_bytes_per_sec=None,
                        eta_seconds=None,
                        output_dir=str(output_dir),
                        completed_count=completed_so_far,
                        failed_count=failed_so_far,
                        skipped_items=list(skipped_items),
                    ),
                )

        opts = self._build_ydl_options(
            req=req,
            output_template=outtmpl,
            ffmpeg_dir=ffmpeg_dir,
            progress_hook=progress_hook,
            postprocessor_hook=postprocessor_hook,
        )

        # Emit initial item start state
        self._publish(
            job,
            DownloadProgressEvent(
                job_id=job.job_id,
                status="starting",
                phase="Connecting to media stream...",
                is_playlist=is_playlist,
                media_kind=req.media_kind,
                playlist_title=playlist_title,
                playlist_total=playlist_total,
                playlist_index=playlist_index,
                current_title=current_item_title,
                percent=0.0,
                overall_percent=_compute_overall(0.0),
                downloaded_bytes=0,
                total_bytes=None,
                output_dir=str(output_dir),
                completed_count=completed_so_far,
                failed_count=failed_so_far,
                skipped_items=list(skipped_items),
            ),
        )

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(item_url, download=True)
            if isinstance(info, dict):
                requested = info.get("requested_downloads") or []
                if requested and isinstance(requested[0], dict):
                    fp = requested[0].get("filepath")
                    if isinstance(fp, str) and fp:
                        captured_final_path = Path(fp)
                if not captured_final_path:
                    prepared = ydl.prepare_filename(info)
                    if req.format_type == "audio" and ffmpeg_dir:
                        captured_final_path = Path(prepared).with_suffix(".mp3")
                    elif req.format_type == "video" and ffmpeg_dir:
                        captured_final_path = Path(prepared).with_suffix(".mp4")
                    else:
                        captured_final_path = Path(prepared)

        # Resolve final file even if postprocessor swapped extension
        if captured_final_path and not captured_final_path.exists():
            expected_ext = ".mp3" if (req.format_type == "audio" and ffmpeg_dir) else ".mp4"
            alt = captured_final_path.with_suffix(expected_ext)
            if alt.exists():
                captured_final_path = alt

        return captured_final_path

    def _run_job_thread(
        self,
        job: DownloadJob,
        normalized_url: str,
        source_platform: str,
    ) -> None:
        req = job.request
        ffmpeg_dir = find_ffmpeg_dir()
        output_dir = ensure_download_dir()

        try:
            if req.is_playlist:
                self._run_playlist_job(job, normalized_url, source_platform, ffmpeg_dir)
            else:
                final_path = self._download_single_item(
                    job=job,
                    item_url=normalized_url,
                    item_title=req.title or "Preparing media...",
                    output_dir=output_dir,
                    filename_prefix="",
                    playlist_index=1,
                    playlist_total=1,
                    playlist_title=None,
                    completed_so_far=0,
                    failed_so_far=0,
                    skipped_items=[],
                    ffmpeg_dir=ffmpeg_dir,
                )

                final_size = (
                    final_path.stat().st_size
                    if final_path and final_path.exists()
                    else job.latest_event.downloaded_bytes
                )
                self._publish(
                    job,
                    DownloadProgressEvent(
                        job_id=job.job_id,
                        status="completed",
                        phase="Download completed",
                        is_playlist=False,
                        media_kind=req.media_kind,
                        playlist_total=1,
                        playlist_index=1,
                        current_title=job.latest_event.current_title or (req.title or "Downloaded"),
                        percent=100.0,
                        overall_percent=100.0,
                        downloaded_bytes=final_size,
                        total_bytes=final_size,
                        speed_bytes_per_sec=None,
                        eta_seconds=0,
                        output_dir=str(output_dir),
                        output_path=str(final_path) if final_path else None,
                        output_filename=final_path.name if final_path else None,
                        final_size_bytes=final_size,
                        completed_count=1,
                        failed_count=0,
                    ),
                    mark_done=True,
                )

        except DownloadCancelledError:
            self._cleanup_part_files(Path(job.latest_event.output_dir or output_dir))
            self._publish(
                job,
                job.latest_event.model_copy(
                    update={
                        "status": "cancelled",
                        "phase": "Download cancelled",
                        "speed_bytes_per_sec": None,
                        "eta_seconds": None,
                    }
                ),
                mark_done=True,
            )
        except Exception as exc:
            self._cleanup_part_files(Path(job.latest_event.output_dir or output_dir))
            message = sanitize_and_log_error(
                exc,
                context=f"Download job {job.job_id} failed ({normalized_url})",
                fallback="Download could not be completed. Check the terminal logs for details.",
            )
            self._publish(
                job,
                job.latest_event.model_copy(
                    update={
                        "status": "error",
                        "phase": "Download failed",
                        "speed_bytes_per_sec": None,
                        "eta_seconds": None,
                        "error_message": message,
                    }
                ),
                mark_done=True,
            )

    def _run_playlist_job(
        self,
        job: DownloadJob,
        normalized_url: str,
        source_platform: str,
        ffmpeg_dir: str | None,
    ) -> None:
        req = job.request
        self._publish(
            job,
            job.latest_event.model_copy(
                update={
                    "status": "starting",
                    "phase": "Loading playlist items...",
                }
            ),
        )

        flat_opts: dict[str, Any] = {
            **build_common_ytdlp_opts(),
            "extract_flat": "in_playlist",
            "ignoreerrors": True,
        }
        with yt_dlp.YoutubeDL(flat_opts) as ydl:
            info = ydl.extract_info(normalized_url, download=False)

        if not info or not info.get("entries"):
            raise RuntimeError("Could not load any playable entries from this playlist.")

        playlist_title = (req.title or info.get("title") or "Playlist").strip()
        folder_name = sanitize_folder_name(playlist_title, fallback="Playlist")
        playlist_dir = ensure_download_dir(folder_name)

        base_host = (
            "https://music.youtube.com"
            if source_platform == "youtube_music"
            else "https://www.youtube.com"
        )

        items: list[tuple[str, str]] = []
        for raw in info.get("entries") or []:
            if not isinstance(raw, dict):
                continue
            vid = raw.get("id")
            title = (raw.get("title") or "").strip()
            if not vid or title in {"[Private video]", "[Deleted video]"}:
                continue
            item_url = raw.get("url")
            if not isinstance(item_url, str) or not item_url.startswith("http"):
                item_url = f"{base_host}/watch?v={vid}"
            items.append((item_url, title or f"Item {len(items) + 1}"))

        if req.selected_indices:
            selected_set = set(req.selected_indices)
            items = [
                entry
                for idx, entry in enumerate(items, start=1)
                if idx in selected_set
            ]

        if not items:
            raise RuntimeError("No downloadable items were selected from this playlist.")

        total_items = len(items)
        pad_width = max(2, len(str(total_items)))
        completed_count = 0
        failed_count = 0
        skipped_items: list[SkippedItem] = []
        total_saved_bytes = 0
        last_saved_path: Path | None = None

        for idx, (item_url, item_title) in enumerate(items, start=1):
            if job.cancel_event.is_set():
                raise DownloadCancelledError("Download cancelled by user.")

            try:
                saved = self._download_single_item(
                    job=job,
                    item_url=item_url,
                    item_title=item_title,
                    output_dir=playlist_dir,
                    filename_prefix=f"{idx:0{pad_width}d} - ",
                    playlist_index=idx,
                    playlist_total=total_items,
                    playlist_title=playlist_title,
                    completed_so_far=completed_count,
                    failed_so_far=failed_count,
                    skipped_items=skipped_items,
                    ffmpeg_dir=ffmpeg_dir,
                )
                completed_count += 1
                if saved and saved.exists():
                    total_saved_bytes += saved.stat().st_size
                    last_saved_path = saved
            except DownloadCancelledError:
                raise
            except (DownloadError, Exception) as exc:
                failed_count += 1
                short_reason = sanitize_and_log_error(
                    exc,
                    context=f"Skipped playlist item #{idx} '{item_title}' ({item_url})",
                    fallback="Unavailable item",
                )
                skipped_items.append(
                    SkippedItem(
                        index=idx,
                        title=item_title,
                        reason=short_reason,
                    )
                )

            # Emit item-completed checkpoint before moving to next item
            overall_after = round((idx / total_items) * 100.0, 1)
            self._publish(
                job,
                DownloadProgressEvent(
                    job_id=job.job_id,
                    status="downloading" if idx < total_items else "processing",
                    phase=(
                        f"Finished {idx} of {total_items}, preparing next..."
                        if idx < total_items
                        else "Finalizing playlist..."
                    ),
                    is_playlist=True,
                    media_kind=req.media_kind,
                    playlist_title=playlist_title,
                    playlist_total=total_items,
                    playlist_index=idx,
                    current_title=item_title,
                    percent=100.0,
                    overall_percent=overall_after,
                    downloaded_bytes=total_saved_bytes,
                    total_bytes=total_saved_bytes or None,
                    output_dir=str(playlist_dir),
                    completed_count=completed_count,
                    failed_count=failed_count,
                    skipped_items=list(skipped_items),
                ),
            )

        if completed_count == 0 and failed_count > 0:
            raise RuntimeError("None of the playlist items could be downloaded.")

        summary_phase = (
            f"Completed {completed_count} of {total_items} items"
            if failed_count == 0
            else f"Completed {completed_count} of {total_items} ({failed_count} skipped)"
        )
        self._publish(
            job,
            DownloadProgressEvent(
                job_id=job.job_id,
                status="completed",
                phase=summary_phase,
                is_playlist=True,
                media_kind=req.media_kind,
                playlist_title=playlist_title,
                playlist_total=total_items,
                playlist_index=total_items,
                current_title=playlist_title,
                percent=100.0,
                overall_percent=100.0,
                downloaded_bytes=total_saved_bytes,
                total_bytes=total_saved_bytes,
                speed_bytes_per_sec=None,
                eta_seconds=0,
                output_dir=str(playlist_dir),
                output_path=str(last_saved_path) if last_saved_path else None,
                output_filename=folder_name,
                final_size_bytes=total_saved_bytes,
                completed_count=completed_count,
                failed_count=failed_count,
                skipped_items=list(skipped_items),
            ),
            mark_done=True,
        )


download_manager = DownloadManager()

