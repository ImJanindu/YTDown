"""Application configuration, developer metadata, and runtime dependency detection."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(PROJECT_ROOT / "backend" / ".env", override=False)

APP_NAME = "YTDown"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "A sleek, minimalist media downloader for YouTube videos, Shorts, playlists, "
    "and YouTube Music tracks & playlists."
)
APP_LICENSE = "MIT"

DEVELOPER_INFO = {
    "name": "Janindu Malshan",
    "github": "https://github.com/imjanindu",
    "linkedin": "https://linkedin.com/in/imjanindu",
    "email": "janindumalshan123@gmail.com",
    "repository": "https://github.com/ImJanindu/YTDown",
}

DEFAULT_DOWNLOAD_DIR = Path(
    os.environ.get("YTDOWN_OUTPUT_DIR", "").strip()
    or str(Path.home() / "Downloads" / "YTDown")
).expanduser()


def ensure_download_dir(subdir: str | None = None) -> Path:
    """Return and ensure existence of the target download directory."""
    target = DEFAULT_DOWNLOAD_DIR / subdir if subdir else DEFAULT_DOWNLOAD_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


def find_ffmpeg_dir() -> str | None:
    """Locate the directory containing ffmpeg (and ffprobe) on PATH or common Windows install paths."""
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        return str(Path(ffmpeg_path).resolve().parent)

    local_app_data = os.environ.get("LOCALAPPDATA")
    candidates: list[Path] = []
    if local_app_data:
        winget_root = Path(local_app_data) / "Microsoft" / "WinGet"
        candidates.append(winget_root / "Links" / "ffmpeg.exe")
        packages_dir = winget_root / "Packages"
        if packages_dir.exists():
            for match in packages_dir.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe"):
                candidates.append(match)
            for match in packages_dir.glob("*ffmpeg*/**/ffmpeg.exe"):
                candidates.append(match)

    candidates.extend(
        [
            Path("C:/ffmpeg/bin/ffmpeg.exe"),
            Path("C:/ProgramData/chocolatey/bin/ffmpeg.exe"),
            Path("C:/Program Files/ffmpeg/bin/ffmpeg.exe"),
        ]
    )

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve().parent)

    return None


def find_js_runtimes() -> dict[str, dict[str, str]]:
    """Detect installed JS runtimes (Deno or Node.js) for yt-dlp YouTube player extraction."""
    runtimes: dict[str, dict[str, str]] = {}
    for runtime in ("deno", "node"):
        path = shutil.which(runtime)
        if path:
            runtimes[runtime] = {"path": path}
    return runtimes


def get_cookies_file() -> str | None:
    """Return an optional user-configured Netscape cookies.txt file path if present."""
    raw = os.environ.get("YTDOWN_COOKIES_FILE", "").strip()
    if not raw:
        return None

    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    if candidate.is_file():
        return str(candidate.resolve())
    return None


ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


def build_common_ytdlp_opts() -> dict[str, Any]:
    """Return shared yt-dlp options for FFmpeg, JS runtime, and optional user cookies."""
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "color": "no_color",
        "socket_timeout": 25,
    }
    ffmpeg_dir = find_ffmpeg_dir()
    if ffmpeg_dir:
        opts["ffmpeg_location"] = ffmpeg_dir

    js_runtimes = find_js_runtimes()
    if js_runtimes:
        opts["js_runtimes"] = js_runtimes

    cookies_file = get_cookies_file()
    if cookies_file:
        opts["cookiefile"] = cookies_file

    return opts


def format_ytdlp_error(exc: Exception) -> str:
    """Convert raw yt-dlp errors into clear, actionable messages for the UI."""
    raw = ANSI_ESCAPE_RE.sub("", str(exc)).strip()
    lowered = raw.lower()
    if "sign in to confirm" in lowered or "not a bot" in lowered:
        return (
            "YouTube requested sign-in verification from this network. "
            "Set YTDOWN_COOKIES_FILE in your .env file to an exported Netscape cookies.txt file."
        )
    if "requested format is not available" in lowered:
        return (
            "No playable stream formats were returned for this item. "
            "Ensure yt-dlp[default] is installed and your cookies.txt (if set) is up to date."
        )
    if "private video" in lowered:
        return "This video is private and cannot be accessed."
    if "video unavailable" in lowered:
        return "This video is unavailable, deleted, or region-restricted."
    if "age-restricted" in lowered or "sign in to confirm your age" in lowered:
        return "This media is age-restricted and requires signed-in cookies (YTDOWN_COOKIES_FILE)."
    cleaned = raw.removeprefix("ERROR:").strip()
    return cleaned or "Unable to load this YouTube link. Please verify the URL and try again."
