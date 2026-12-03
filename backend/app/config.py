"""Application configuration, developer metadata, runtime detection, and error sanitization."""

from __future__ import annotations

import logging
import os
import re
import shutil
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(PROJECT_ROOT / "backend" / ".env", override=False)

# Configure terminal logger for full diagnostic output
logger = logging.getLogger("ytdown")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%H:%M:%S")
    )
    logger.addHandler(_handler)
logger.setLevel(logging.INFO)
logger.propagate = False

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

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


class _YtdlpTerminalLogger:
    """Routes yt-dlp error diagnostics exclusively to the backend terminal log."""

    def debug(self, msg: str) -> None:
        return None

    def info(self, msg: str) -> None:
        return None

    def warning(self, msg: str) -> None:
        return None

    def error(self, msg: str) -> None:
        cleaned = ANSI_ESCAPE_RE.sub("", str(msg)).strip()
        if cleaned:
            logger.error("[yt-dlp] %s", cleaned)


_ytdlp_logger = _YtdlpTerminalLogger()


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


def build_common_ytdlp_opts() -> dict[str, Any]:
    """Return shared yt-dlp options for FFmpeg, JS runtime, terminal logger, and cookies."""
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "color": "no_color",
        "socket_timeout": 25,
        "logger": _ytdlp_logger,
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


# User-facing messages created explicitly by YTDown domain checks
_SAFE_APP_PREFIXES = (
    "No playable media",
    "This playlist appears to be empty",
    "Could not load any playable entries",
    "No downloadable items were selected",
    "None of the playlist items could be downloaded",
)


def format_ytdlp_error(exc: Exception, fallback: str | None = None) -> str:
    """Map raw exceptions into concise, user-friendly UI messages without internal noise."""
    raw = ANSI_ESCAPE_RE.sub("", str(exc)).strip()
    lowered = raw.lower()

    if any(raw.startswith(prefix) for prefix in _SAFE_APP_PREFIXES):
        return raw

    if "sign in to confirm" in lowered and ("not a bot" in lowered or "cookies" in lowered):
        return (
            "YouTube requires sign-in verification on this network. "
            "Please configure a valid cookies.txt file in .env."
        )
    if "age-restricted" in lowered or "confirm your age" in lowered or "inappropriate for some users" in lowered:
        return "This media is age-restricted and requires signed-in YouTube cookies."
    if "members-only" in lowered or "join this channel" in lowered or "music premium" in lowered or "requires payment" in lowered:
        return "This content is restricted to channel members or YouTube Music Premium subscribers."
    if "private video" in lowered or "private playlist" in lowered or "playlist is private" in lowered:
        return "This video or playlist is private and cannot be accessed."
    if (
        "available in your country" in lowered
        or "blocked it in your country" in lowered
        or "geo-restricted" in lowered
    ):
        return "This content is region-locked and unavailable in your country."
    if (
        "video unavailable" in lowered
        or "has been removed" in lowered
        or "account associated with this video has been terminated" in lowered
        or "playlist does not exist" in lowered
        or "does not exist" in lowered
        or "copyright claim" in lowered
    ):
        return "This media is unavailable or has been removed from YouTube."
    if "premieres in" in lowered or "live event will begin" in lowered or "this live stream" in lowered:
        return "This live stream or premiere is not available for download yet."
    if (
        "requested format is not available" in lowered
        or "only images are available" in lowered
        or "no video formats found" in lowered
    ):
        return "No playable media streams are available for this link."
    if "http error 429" in lowered or "too many requests" in lowered:
        return "YouTube temporarily rate-limited requests from this network. Please try again shortly."
    if "http error 403" in lowered or "403: forbidden" in lowered:
        return "YouTube denied stream access (HTTP 403). Try refreshing your cookies.txt file."
    if (
        "timed out" in lowered
        or "timeout" in lowered
        or "urlopen error" in lowered
        or "getaddrinfo failed" in lowered
        or "connection reset" in lowered
        or "network is unreachable" in lowered
        or "ssl:" in lowered
    ):
        return "Network connection to YouTube failed or timed out. Please check your connection and try again."
    if "ffmpeg" in lowered or "ffprobe" in lowered or "postprocessing" in lowered:
        return "Audio/video processing failed. Please ensure FFmpeg is properly installed."
    if (
        isinstance(exc, (PermissionError, OSError))
        or "no space left" in lowered
        or "permission denied" in lowered
        or "disk full" in lowered
    ):
        return "Could not write the file to disk. Check folder permissions and free storage space."

    return fallback or "Could not process this YouTube link. Check the terminal logs for details."


def sanitize_and_log_error(
    exc: Exception,
    context: str,
    fallback: str | None = None,
) -> str:
    """Log the full unfiltered error + traceback to the terminal and return a sanitized UI message."""
    raw_clean = ANSI_ESCAPE_RE.sub("", str(exc)).strip()
    logger.error("%s: %s", context, raw_clean or repr(exc), exc_info=exc)
    return format_ytdlp_error(exc, fallback=fallback)
