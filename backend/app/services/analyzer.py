"""Media metadata and available quality extractor backed by yt-dlp."""

from __future__ import annotations

import asyncio
from typing import Any

import yt_dlp
from yt_dlp.utils import DownloadError

from app.config import build_common_ytdlp_opts, sanitize_and_log_error
from app.schemas.media import (
    AnalyzeResponse,
    AnalyzeScope,
    AudioQualityOption,
    PlaylistEntry,
    VideoQualityOption,
)
from app.services.url_detector import DetectedURL, detect_youtube_url

STANDARD_VIDEO_HEIGHTS = [2160, 1440, 1080, 720, 480, 360, 240, 144]
PLAYLIST_VIDEO_HEIGHTS = [2160, 1440, 1080, 720, 480, 360]
MP3_BITRATES = [
    (320, "Studio"),
    (256, "High"),
    (192, "Balanced"),
    (128, "Compact"),
]


class MediaAnalysisError(RuntimeError):
    """Raised when yt-dlp cannot inspect the supplied URL."""


def _resolution_badge(height: int) -> str | None:
    if height >= 2160:
        return "4K UHD"
    if height >= 1440:
        return "2K QHD"
    if height >= 1080:
        return "Full HD"
    if height >= 720:
        return "HD"
    return None


def _estimate_stream_bytes(fmt: dict[str, Any], duration: int | None) -> int | None:
    size = fmt.get("filesize") or fmt.get("filesize_approx")
    if size and isinstance(size, (int, float)) and size > 0:
        return int(size)
    bitrate_kbps = fmt.get("tbr") or fmt.get("vbr") or fmt.get("abr")
    if bitrate_kbps and duration and duration > 0:
        return int((float(bitrate_kbps) * 1000.0 / 8.0) * duration)
    return None


def _best_thumbnail(info: dict[str, Any], fallback_id: str | None = None) -> str | None:
    thumb = info.get("thumbnail")
    if isinstance(thumb, str) and thumb.startswith("http"):
        return thumb
    thumbnails = info.get("thumbnails")
    if isinstance(thumbnails, list) and thumbnails:
        # Prefer the highest-resolution thumbnail with a valid URL
        for item in reversed(thumbnails):
            url = item.get("url") if isinstance(item, dict) else None
            if isinstance(url, str) and url.startswith("http"):
                return url
    if fallback_id:
        return f"https://i.ytimg.com/vi/{fallback_id}/hqdefault.jpg"
    return None


def _build_audio_options(total_duration: int | None) -> list[AudioQualityOption]:
    options: list[AudioQualityOption] = []
    for bitrate, badge in MP3_BITRATES:
        est_size: int | None = None
        if total_duration and total_duration > 0:
            est_size = int((bitrate * 1000.0 / 8.0) * total_duration)
        options.append(
            AudioQualityOption(
                id=f"{bitrate}kbps",
                label=f"{bitrate} kbps",
                bitrate_kbps=bitrate,
                ext="mp3",
                estimated_size_bytes=est_size,
                badge=badge,
            )
        )
    return options


def _extract_video_qualities(info: dict[str, Any]) -> list[VideoQualityOption]:
    formats: list[dict[str, Any]] = info.get("formats") or []
    duration = info.get("duration")
    duration_int = int(duration) if isinstance(duration, (int, float)) and duration > 0 else None

    # Find best audio stream size for estimating combined DASH video+audio file size
    best_audio_bytes = 0
    for fmt in formats:
        vcodec = fmt.get("vcodec")
        acodec = fmt.get("acodec")
        if vcodec == "none" and acodec and acodec != "none":
            est = _estimate_stream_bytes(fmt, duration_int)
            if est and est > best_audio_bytes:
                best_audio_bytes = est

    # Group best candidate per resolution height
    best_by_height: dict[int, dict[str, Any]] = {}
    for fmt in formats:
        vcodec = fmt.get("vcodec")
        height = fmt.get("height")
        if not vcodec or vcodec == "none" or not isinstance(height, int) or height < 144:
            continue

        # Map unusual aspect ratios (e.g. vertical Shorts 1080x1920 -> width 1080, height 1920)
        width = fmt.get("width")
        effective_height = min(height, width) if isinstance(width, int) and width > 0 else height
        snapped = min(STANDARD_VIDEO_HEIGHTS, key=lambda h: abs(h - effective_height))
        if abs(snapped - effective_height) > 120:
            snapped = effective_height

        existing = best_by_height.get(snapped)
        fmt_fps = int(round(fmt.get("fps") or 0))
        fmt_tbr = float(fmt.get("tbr") or fmt.get("vbr") or 0)
        prefers_mp4 = 1 if fmt.get("ext") == "mp4" else 0
        candidate_score = (prefers_mp4, fmt_fps, fmt_tbr)

        if existing is None or candidate_score > existing["score"]:
            video_bytes = _estimate_stream_bytes(fmt, duration_int)
            has_audio = bool(fmt.get("acodec") and fmt.get("acodec") != "none")
            total_est = None
            if video_bytes:
                total_est = video_bytes if has_audio else (video_bytes + best_audio_bytes)
            best_by_height[snapped] = {
                "score": candidate_score,
                "height": snapped,
                "fps": fmt_fps if fmt_fps >= 48 else None,
                "estimated_size_bytes": total_est,
            }

    options: list[VideoQualityOption] = []
    for height in sorted(best_by_height.keys(), reverse=True):
        entry = best_by_height[height]
        fps = entry["fps"]
        label = f"{height}p" + (f"{fps}" if fps and fps >= 50 else "")
        options.append(
            VideoQualityOption(
                id=f"{height}p",
                label=label,
                height=height,
                fps=fps,
                ext="mp4",
                estimated_size_bytes=entry["estimated_size_bytes"],
                badge=_resolution_badge(height),
            )
        )

    # Fallback if YouTube returned an unusual format table
    if not options:
        for height in [1080, 720, 480, 360]:
            options.append(
                VideoQualityOption(
                    id=f"{height}p",
                    label=f"{height}p",
                    height=height,
                    ext="mp4",
                    badge=_resolution_badge(height),
                )
            )
    return options


def _build_playlist_video_options(total_duration: int | None) -> list[VideoQualityOption]:
    # Approximate aggregate bitrate (kbps) per target resolution for helpful playlist estimates
    approx_kbps = {
        2160: 14000,
        1440: 7500,
        1080: 3800,
        720: 1900,
        480: 950,
        360: 550,
    }
    options: list[VideoQualityOption] = []
    for height in PLAYLIST_VIDEO_HEIGHTS:
        est_size: int | None = None
        if total_duration and total_duration > 0:
            est_size = int((approx_kbps[height] * 1000.0 / 8.0) * total_duration)
        options.append(
            VideoQualityOption(
                id=f"{height}p",
                label=f"{height}p",
                height=height,
                ext="mp4",
                estimated_size_bytes=est_size,
                badge=_resolution_badge(height),
            )
        )
    return options


def _analyze_sync(detected: DetectedURL) -> AnalyzeResponse:
    ydl_opts: dict[str, Any] = {
        **build_common_ytdlp_opts(),
        "skip_download": True,
    }

    if detected.is_playlist:
        ydl_opts["extract_flat"] = "in_playlist"
        ydl_opts["noplaylist"] = False
        ydl_opts["ignoreerrors"] = True
    else:
        ydl_opts["noplaylist"] = True
        ydl_opts["ignoreerrors"] = False

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(detected.normalized_url, download=False)
    except DownloadError as exc:
        raise MediaAnalysisError(
            sanitize_and_log_error(
                exc,
                context=f"Media analysis failed for {detected.normalized_url}",
                fallback="Unable to load this YouTube link. Please verify the URL and try again.",
            )
        ) from exc
    except Exception as exc:
        raise MediaAnalysisError(
            sanitize_and_log_error(
                exc,
                context=f"Unexpected analysis error for {detected.normalized_url}",
                fallback="Unable to analyze this YouTube link right now. Please try again.",
            )
        ) from exc

    if not info:
        raise MediaAnalysisError(
            "No playable media was found at this link. Please check the URL and try again."
        )

    is_playlist_result = detected.is_playlist or info.get("_type") == "playlist"
    default_mode = "audio" if detected.source_platform == "youtube_music" else "video"

    if is_playlist_result:
        raw_entries = info.get("entries") or []
        entries: list[PlaylistEntry] = []
        total_duration = 0
        has_duration = False

        for raw in raw_entries:
            if not isinstance(raw, dict):
                continue
            vid = raw.get("id") or ""
            title = (raw.get("title") or "").strip()
            if not vid or title in {"[Private video]", "[Deleted video]"}:
                continue
            dur_val = raw.get("duration")
            dur_int = int(dur_val) if isinstance(dur_val, (int, float)) and dur_val > 0 else None
            if dur_int:
                total_duration += dur_int
                has_duration = True

            base = (
                "https://music.youtube.com"
                if detected.source_platform == "youtube_music"
                else "https://www.youtube.com"
            )
            entry_url = raw.get("url")
            if not isinstance(entry_url, str) or not entry_url.startswith("http"):
                entry_url = f"{base}/watch?v={vid}"

            entries.append(
                PlaylistEntry(
                    index=len(entries) + 1,
                    id=vid,
                    title=title or f"Item {len(entries) + 1}",
                    artist=raw.get("uploader") or raw.get("channel") or raw.get("artist"),
                    duration=dur_int,
                    thumbnail=_best_thumbnail(raw, fallback_id=vid),
                    url=entry_url,
                )
            )

        if not entries:
            raise MediaAnalysisError(
                "This playlist appears to be empty or contains only private/unavailable items."
            )

        playlist_thumb = _best_thumbnail(info) or (entries[0].thumbnail if entries else None)
        agg_duration = total_duration if has_duration else None
        media_kind = (
            "music_playlist" if detected.source_platform == "youtube_music" else "video_playlist"
        )

        return AnalyzeResponse(
            url=detected.original_url,
            normalized_url=detected.normalized_url,
            media_kind=media_kind,
            source_platform=detected.source_platform,
            is_playlist=True,
            has_playlist_context=detected.has_playlist_context,
            playlist_url=detected.playlist_url,
            single_url=detected.single_url,
            default_mode=default_mode,
            title=(info.get("title") or "Untitled Playlist").strip(),
            uploader=info.get("uploader") or info.get("channel") or "YouTube",
            thumbnail=playlist_thumb,
            duration=agg_duration,
            item_count=len(entries),
            video_qualities=_build_playlist_video_options(agg_duration),
            audio_qualities=_build_audio_options(agg_duration),
            entries=entries,
        )

    # Single video or single YouTube Music track
    duration_val = info.get("duration")
    duration_int = (
        int(duration_val) if isinstance(duration_val, (int, float)) and duration_val > 0 else None
    )
    artist_or_channel = (
        info.get("artist")
        or info.get("creator")
        or info.get("uploader")
        or info.get("channel")
        or "YouTube"
    )

    return AnalyzeResponse(
        url=detected.original_url,
        normalized_url=detected.normalized_url,
        media_kind=detected.media_kind,
        source_platform=detected.source_platform,
        is_playlist=False,
        has_playlist_context=detected.has_playlist_context,
        playlist_url=detected.playlist_url,
        single_url=detected.single_url,
        default_mode=default_mode,
        title=(info.get("track") or info.get("title") or "Untitled Media").strip(),
        uploader=artist_or_channel,
        thumbnail=_best_thumbnail(info, fallback_id=info.get("id")),
        duration=duration_int,
        item_count=1,
        video_qualities=_extract_video_qualities(info),
        audio_qualities=_build_audio_options(duration_int),
        entries=[],
    )


async def analyze_url(raw_url: str, scope: AnalyzeScope = "auto") -> AnalyzeResponse:
    """Validate and inspect a YouTube or YouTube Music URL asynchronously."""
    detected = detect_youtube_url(raw_url, scope=scope)
    return await asyncio.to_thread(_analyze_sync, detected)

