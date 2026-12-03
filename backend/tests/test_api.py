"""API contract and end-to-end integration tests for YTDown FastAPI routes."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from yt_dlp.utils import DownloadError

from app.config import (
    find_ffmpeg_dir,
    find_js_runtimes,
    format_ytdlp_error,
    get_cookies_file,
    logger as ytdown_logger,
    sanitize_and_log_error,
)
from app.main import app
from app.services import analyzer, downloader
from app.services.analyzer import _build_audio_options, _extract_video_qualities
from app.services.downloader import sanitize_folder_name

client = TestClient(app)


def test_system_info_endpoint() -> None:
    response = client.get("/api/system/info")
    assert response.status_code == 200
    body = response.json()
    assert body["app_name"] == "YTDown"
    assert body["version"] == "1.0.0"
    assert body["developer"]["name"] == "Janindu Malshan"
    assert body["developer"]["github"] == "https://github.com/imjanindu"
    assert body["developer"]["linkedin"] == "https://linkedin.com/in/imjanindu"
    assert body["developer"]["email"] == "janindumalshan123@gmail.com"
    assert isinstance(body["yt_dlp_version"], str)


def test_ffmpeg_and_js_runtime_detected_on_host() -> None:
    ffmpeg_dir = find_ffmpeg_dir()
    assert ffmpeg_dir is not None
    ffmpeg_exe = Path(ffmpeg_dir) / "ffmpeg.exe"
    ffprobe_exe = Path(ffmpeg_dir) / "ffprobe.exe"
    assert ffmpeg_exe.is_file()
    assert ffprobe_exe.is_file()
    res = subprocess.run([str(ffmpeg_exe), "-version"], capture_output=True, text=True, check=True)
    assert "ffmpeg version" in res.stdout.lower()

    runtimes = find_js_runtimes()
    assert "node" in runtimes or "deno" in runtimes


def test_analyze_rejects_non_youtube_url() -> None:
    response = client.post("/api/analyze", json={"url": "https://example.com/video"})
    assert response.status_code == 400
    assert "Unsupported link" in response.json()["detail"]


def test_download_missing_job_returns_404() -> None:
    assert client.get("/api/downloads/nonexistent").status_code == 404
    assert client.post("/api/downloads/nonexistent/cancel").status_code == 404
    assert client.get("/api/downloads/nonexistent/file").status_code == 404


def test_extract_video_qualities_deduplicates_and_estimates_combined_size() -> None:
    sample_info = {
        "duration": 100,
        "formats": [
            {"vcodec": "none", "acodec": "mp4a.40.2", "filesize": 2_000_000, "abr": 128},
            {
                "vcodec": "avc1",
                "acodec": "none",
                "height": 1080,
                "width": 1920,
                "fps": 60,
                "ext": "mp4",
                "filesize": 20_000_000,
            },
            {
                "vcodec": "vp9",
                "acodec": "none",
                "height": 1080,
                "width": 1920,
                "fps": 30,
                "ext": "webm",
                "filesize": 18_000_000,
            },
            {
                "vcodec": "avc1",
                "acodec": "mp4a.40.2",
                "height": 720,
                "width": 1280,
                "fps": 30,
                "ext": "mp4",
                "filesize": 12_000_000,
            },
        ],
    }
    qualities = _extract_video_qualities(sample_info)
    assert [q.height for q in qualities] == [1080, 720]
    assert qualities[0].label == "1080p60"
    assert qualities[0].estimated_size_bytes == 22_000_000
    assert qualities[1].estimated_size_bytes == 12_000_000


def test_build_audio_options_returns_standard_mp3_bitrates() -> None:
    options = _build_audio_options(total_duration=240)
    assert [o.bitrate_kbps for o in options] == [320, 256, 192, 128]
    assert options[0].estimated_size_bytes == 9_600_000
    assert options[-1].estimated_size_bytes == 3_840_000


def test_sanitize_folder_name_strips_windows_forbidden_chars() -> None:
    assert sanitize_folder_name('Chill: Lo-Fi / Beats? <2026> "Mix"...') == "Chill Lo-Fi Beats 2026 Mix"
    assert sanitize_folder_name("   ...   ", fallback="MyPlaylist") == "MyPlaylist"


def test_format_ytdlp_error_messages() -> None:
    assert "cookies.txt" in format_ytdlp_error(
        Exception("ERROR: [youtube] xyz: Sign in to confirm you're not a bot.")
    )
    assert "private" in format_ytdlp_error(Exception("Private video")).lower()
    assert "unavailable" in format_ytdlp_error(Exception("Video unavailable")).lower()
    assert "region-locked" in format_ytdlp_error(
        Exception("The uploader has not made this video available in your country")
    ).lower()
    assert "playable media streams" in format_ytdlp_error(
        Exception("\x1b[0;31mERROR:\x1b[0m [youtube] id: Requested format is not available. Use --list-formats")
    ).lower()
    assert "timed out" in format_ytdlp_error(
        Exception("urlopen error _ssl.c:1011: The handshake operation timed out")
    ).lower()


def test_unknown_verbose_errors_are_sanitized_for_ui_and_logged_in_full() -> None:
    import logging

    records: list[logging.LogRecord] = []

    class CaptureHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record)

    handler = CaptureHandler()
    ytdown_logger.addHandler(handler)
    try:
        verbose_exc = RuntimeError(
            "\x1b[0;31mERROR:\x1b[0m [youtube:tab] PL123: Internal extractor trace "
            "--some-internal-cli-flag https://internal.example/stacktrace " + ("X" * 300)
        )
        ui_msg = sanitize_and_log_error(
            verbose_exc,
            context="Analyze failed",
            fallback="Unable to load this YouTube link. Please verify the URL and try again.",
        )
    finally:
        ytdown_logger.removeHandler(handler)

    # UI gets a concise, clean, human-readable message without raw flags/URLs/ANSI codes
    assert ui_msg == "Unable to load this YouTube link. Please verify the URL and try again."
    assert "\x1b" not in ui_msg
    assert "--some-internal-cli-flag" not in ui_msg
    assert len(ui_msg) < 120

    # Terminal logger receives the full unfiltered diagnostic error and exc_info
    assert len(records) == 1
    logged_text = records[0].getMessage()
    assert "--some-internal-cli-flag" in logged_text
    assert ("X" * 300) in logged_text
    assert records[0].exc_info is not None


def test_validation_error_returns_clean_sanitized_message() -> None:
    response = client.post("/api/analyze", json={"url": "x"})
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert isinstance(detail, str)
    assert "Invalid request" in detail


def test_get_cookies_file_resolves_existing_and_ignores_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cookie_file = tmp_path / "cookies.txt"
    cookie_file.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")

    monkeypatch.setenv("YTDOWN_COOKIES_FILE", str(cookie_file))
    assert get_cookies_file() == str(cookie_file.resolve())

    monkeypatch.setenv("YTDOWN_COOKIES_FILE", str(tmp_path / "does-not-exist.txt"))
    assert get_cookies_file() is None

    monkeypatch.delenv("YTDOWN_COOKIES_FILE", raising=False)
    assert get_cookies_file() is None


def test_analyze_youtube_music_playlist_integration(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePlaylistYDL:
        def __init__(self, opts: dict[str, Any]) -> None:
            self.opts = opts

        def __enter__(self) -> "FakePlaylistYDL":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, url: str, download: bool = False) -> dict[str, Any]:
            assert download is False
            return {
                "_type": "playlist",
                "title": "Midnight Coding Mix",
                "uploader": "Janindu",
                "entries": [
                    {"id": f"trk{i}", "title": f"Track {i}", "duration": 180, "uploader": "Artist"}
                    for i in range(1, 11)
                ],
            }

    monkeypatch.setattr(analyzer.yt_dlp, "YoutubeDL", FakePlaylistYDL)
    resp = client.post(
        "/api/analyze",
        json={"url": "https://music.youtube.com/playlist?list=PLTEST123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["media_kind"] == "music_playlist"
    assert data["default_mode"] == "audio"
    assert data["is_playlist"] is True
    assert data["item_count"] == 10
    assert len(data["entries"]) == 10
    assert [q["bitrate_kbps"] for q in data["audio_qualities"]] == [320, 256, 192, 128]


def test_single_mp3_download_sse_and_file_serving(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(downloader, "DEFAULT_DOWNLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        downloader,
        "ensure_download_dir",
        lambda subdir=None: (
            (tmp_path / subdir if subdir else tmp_path).mkdir(parents=True, exist_ok=True)
            or (tmp_path / subdir if subdir else tmp_path)
        ),
    )
    # Also align router path safety root with tmp_path
    from app.routers import downloads as downloads_router

    monkeypatch.setattr(downloads_router, "DEFAULT_DOWNLOAD_DIR", tmp_path)

    class FakeDownloadYDL:
        def __init__(self, opts: dict[str, Any]) -> None:
            self.opts = opts

        def __enter__(self) -> "FakeDownloadYDL":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, url: str, download: bool = True) -> dict[str, Any]:
            target_file = tmp_path / "Synthwave Dream.mp3"
            target_file.write_bytes(b"ID3" + b"\x00" * 4096)

            for hook in self.opts.get("progress_hooks", []):
                hook(
                    {
                        "status": "downloading",
                        "downloaded_bytes": 2048,
                        "total_bytes": 4099,
                        "speed": 512000.0,
                        "eta": 4,
                        "info_dict": {"title": "Synthwave Dream"},
                    }
                )
                hook(
                    {
                        "status": "finished",
                        "downloaded_bytes": 4099,
                        "total_bytes": 4099,
                        "filename": str(target_file),
                        "info_dict": {"title": "Synthwave Dream"},
                    }
                )

            for pp_hook in self.opts.get("postprocessor_hooks", []):
                pp_hook(
                    {
                        "status": "started",
                        "postprocessor": "FFmpegExtractAudio",
                        "info_dict": {"filepath": str(target_file)},
                    }
                )

            return {
                "title": "Synthwave Dream",
                "requested_downloads": [{"filepath": str(target_file)}],
            }

        def prepare_filename(self, info: dict[str, Any]) -> str:
            return str(tmp_path / "Synthwave Dream.webm")

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FakeDownloadYDL)

    start = client.post(
        "/api/downloads",
        json={
            "url": "https://music.youtube.com/watch?v=abc12345678",
            "format_type": "audio",
            "quality": "320kbps",
            "is_playlist": False,
            "media_kind": "music",
            "title": "Synthwave Dream",
        },
    )
    assert start.status_code == 200
    job_id = start.json()["job_id"]

    events: list[dict[str, Any]] = []
    with client.stream("GET", f"/api/downloads/{job_id}/events") as stream:
        assert stream.status_code == 200
        for line in stream.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))

    assert events, "Expected SSE progress events"
    final = events[-1]
    assert final["status"] == "completed"
    assert final["percent"] == 100.0
    assert final["final_size_bytes"] == 4099
    assert final["output_filename"] == "Synthwave Dream.mp3"

    file_resp = client.get(f"/api/downloads/{job_id}/file")
    assert file_resp.status_code == 200
    assert len(file_resp.content) == 4099


def test_playlist_download_tracks_1_of_n_and_skips_unavailable_items(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(downloader, "DEFAULT_DOWNLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        downloader,
        "ensure_download_dir",
        lambda subdir=None: (
            (tmp_path / subdir if subdir else tmp_path).mkdir(parents=True, exist_ok=True)
            or (tmp_path / subdir if subdir else tmp_path)
        ),
    )

    class FakePlaylistDownloadYDL:
        def __init__(self, opts: dict[str, Any]) -> None:
            self.opts = opts

        def __enter__(self) -> "FakePlaylistDownloadYDL":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, url: str, download: bool = False) -> dict[str, Any]:
            if not download:
                return {
                    "_type": "playlist",
                    "title": "Focus Beats",
                    "entries": [
                        {"id": "v1", "title": "First Song"},
                        {"id": "v2", "title": "Region Locked Song"},
                        {"id": "v3", "title": "Third Song"},
                    ],
                }
            if "v2" in url:
                raise DownloadError("Video unavailable in your country")

            playlist_dir = tmp_path / "Focus Beats"
            playlist_dir.mkdir(parents=True, exist_ok=True)
            out_file = playlist_dir / f"{url[-2:]}.mp3"
            out_file.write_bytes(b"MP3DATA" * 200)
            for hook in self.opts.get("progress_hooks", []):
                hook(
                    {
                        "status": "finished",
                        "downloaded_bytes": 1400,
                        "total_bytes": 1400,
                        "filename": str(out_file),
                        "info_dict": {"title": url[-2:]},
                    }
                )
            return {"title": url[-2:], "requested_downloads": [{"filepath": str(out_file)}]}

        def prepare_filename(self, info: dict[str, Any]) -> str:
            return str(tmp_path / "Focus Beats" / f"{info['title']}.mp3")

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FakePlaylistDownloadYDL)

    start = client.post(
        "/api/downloads",
        json={
            "url": "https://music.youtube.com/playlist?list=PLFOCUS",
            "format_type": "audio",
            "quality": "256kbps",
            "is_playlist": True,
            "media_kind": "music_playlist",
            "title": "Focus Beats",
        },
    )
    assert start.status_code == 200
    job_id = start.json()["job_id"]

    events: list[dict[str, Any]] = []
    with client.stream("GET", f"/api/downloads/{job_id}/events") as stream:
        for line in stream.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))

    final = events[-1]
    assert final["status"] == "completed"
    assert final["is_playlist"] is True
    assert final["playlist_total"] == 3
    assert final["completed_count"] == 2
    assert final["failed_count"] == 1
    assert len(final["skipped_items"]) == 1
    assert final["skipped_items"][0]["index"] == 2
    assert final["final_size_bytes"] == 2800
