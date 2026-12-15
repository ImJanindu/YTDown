"""Application configuration, persistent user settings, runtime detection, and error sanitization."""

from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
import shutil
import sys
import threading
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def get_bundle_dir() -> Path:
    """Return the PyInstaller bundle directory when frozen, else the repository root."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")).resolve()
    return Path(__file__).resolve().parents[2]


PROJECT_ROOT = get_bundle_dir()
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(PROJECT_ROOT / "backend" / ".env", override=False)

BUILTIN_DEFAULT_DOWNLOAD_DIR = (Path.home() / "Downloads" / "YTDown").resolve()
USER_DATA_DIR = (Path.home() / "YTDown").resolve()
USER_CONFIG_FILE = USER_DATA_DIR / "config.json"
USER_LOG_FILE = USER_DATA_DIR / "ytdown.log"

# Configure terminal + rotating file logger (safe in --windowed PyInstaller builds where stderr is None)
logger = logging.getLogger("ytdown")
if not logger.handlers:
    _formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S"
    )
    if sys.stderr is not None:
        _stream_handler = logging.StreamHandler(sys.stderr)
        _stream_handler.setFormatter(_formatter)
        logger.addHandler(_stream_handler)
    try:
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        _file_handler = RotatingFileHandler(
            USER_LOG_FILE, maxBytes=2_000_000, backupCount=2, encoding="utf-8"
        )
        _file_handler.setFormatter(_formatter)
        logger.addHandler(_file_handler)
    except OSError:
        pass
logger.setLevel(logging.INFO)
logger.propagate = False

APP_NAME = "YTDown"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "A sleek, minimalist desktop media downloader for YouTube videos, Shorts, playlists, "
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

_config_lock = threading.RLock()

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


def is_desktop_mode() -> bool:
    """Return True when running inside the native Windows desktop shell."""
    return os.environ.get("YTDOWN_DESKTOP") == "1" or bool(getattr(sys, "frozen", False))


def _resolve_optional_path(raw: str | None) -> Path | None:
    if not raw or not raw.strip():
        return None
    candidate = Path(raw.strip()).expanduser()
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return candidate.resolve()


def load_user_config() -> dict[str, Any]:
    """Read the persisted user JSON configuration from ~/YTDown/config.json."""
    with _config_lock:
        if not USER_CONFIG_FILE.is_file():
            return {}
        try:
            data = json.loads(USER_CONFIG_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to read %s: %s", USER_CONFIG_FILE, exc)
            return {}


def _write_user_config(data: dict[str, Any]) -> None:
    with _config_lock:
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp_path = USER_CONFIG_FILE.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp_path.replace(USER_CONFIG_FILE)


def initialize_user_config() -> dict[str, Any]:
    """Ensure ~/YTDown/config.json exists with sensible defaults on first launch."""
    with _config_lock:
        if USER_CONFIG_FILE.is_file():
            cfg = load_user_config()
            # Auto-clear any stale cookies path whose file is now missing
            raw_cookies = cfg.get("cookies_file")
            if isinstance(raw_cookies, str) and raw_cookies.strip():
                if not Path(raw_cookies.strip()).expanduser().is_file():
                    cfg["cookies_file"] = None
                    try:
                        _write_user_config(cfg)
                    except OSError:
                        pass
            return cfg

        env_dir = _resolve_optional_path(os.environ.get("YTDOWN_OUTPUT_DIR"))

        # By default, do not pre-select any cookies file; let the user choose freely in Settings.
        initial: dict[str, Any] = {
            "download_dir": str(env_dir or BUILTIN_DEFAULT_DOWNLOAD_DIR),
            "cookies_file": None,
        }
        try:
            _write_user_config(initial)
        except OSError as exc:
            logger.warning("Could not initialize %s: %s", USER_CONFIG_FILE, exc)
        return initial


def get_window_state() -> dict[str, Any] | None:
    """Return saved window geometry (x, y, width, height, maximized) if valid."""
    cfg = load_user_config()
    win = cfg.get("window")
    if not isinstance(win, dict):
        return None
    try:
        x = int(win["x"])
        y = int(win["y"])
        width = int(win["width"])
        height = int(win["height"])
        maximized = bool(win.get("maximized", False))
    except (KeyError, TypeError, ValueError):
        return None

    if width < 400 or height < 300 or x <= -16000 or y <= -16000:
        return None

    return {
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "maximized": maximized,
    }


def save_window_state(
    x: int,
    y: int,
    width: int,
    height: int,
    maximized: bool = False,
) -> None:
    """Persist the desktop window position and size to ~/YTDown/config.json."""
    if width < 400 or height < 300 or x <= -16000 or y <= -16000:
        return

    with _config_lock:
        current = load_user_config()
        if not current:
            current = {
                "download_dir": str(get_download_dir()),
                "cookies_file": get_configured_cookies_path(),
            }
        current["window"] = {
            "x": int(x),
            "y": int(y),
            "width": int(width),
            "height": int(height),
            "maximized": bool(maximized),
        }
        try:
            _write_user_config(current)
        except OSError as exc:
            logger.warning("Could not save window position to %s: %s", USER_CONFIG_FILE, exc)


def save_user_config(
    download_dir: str | None = None,
    cookies_file: str | None = None,
    update_cookies: bool = False,
) -> dict[str, Any]:
    """Validate and persist updated user settings into ~/YTDown/config.json."""
    with _config_lock:
        current = load_user_config()
        if not current:
            current = {
                "download_dir": str(get_download_dir()),
                "cookies_file": get_configured_cookies_path(),
            }

        if download_dir is not None:
            cleaned_dir = download_dir.strip()
            target_dir = (
                Path(cleaned_dir).expanduser().resolve()
                if cleaned_dir
                else BUILTIN_DEFAULT_DOWNLOAD_DIR
            )
            target_dir.mkdir(parents=True, exist_ok=True)
            current["download_dir"] = str(target_dir)

        if update_cookies:
            cleaned_cookies = (cookies_file or "").strip()
            if not cleaned_cookies:
                current["cookies_file"] = None
            else:
                cookie_path = Path(cleaned_cookies).expanduser().resolve()
                if not cookie_path.is_file():
                    raise ValueError("Selected cookies file does not exist.")
                current["cookies_file"] = str(cookie_path)

        _write_user_config(current)
        return current


def get_download_dir() -> Path:
    """Return the active download directory (config.json -> env -> ~/Downloads/YTDown)."""
    cfg = load_user_config()
    cfg_dir = cfg.get("download_dir")
    if isinstance(cfg_dir, str) and cfg_dir.strip():
        return Path(cfg_dir.strip()).expanduser().resolve()

    env_dir = _resolve_optional_path(os.environ.get("YTDOWN_OUTPUT_DIR"))
    if env_dir:
        return env_dir

    return BUILTIN_DEFAULT_DOWNLOAD_DIR


def ensure_download_dir(subdir: str | None = None) -> Path:
    """Return and ensure existence of the active target download directory."""
    base = get_download_dir()
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_configured_cookies_path() -> str | None:
    """Return the user-selected cookies.txt path, auto-clearing the selection if the file is missing."""
    with _config_lock:
        cfg = load_user_config()
        val = cfg.get("cookies_file")
        if not isinstance(val, str) or not val.strip():
            return None

        resolved = Path(val.strip()).expanduser().resolve()
        if resolved.is_file():
            return str(resolved)

        # File was deleted or moved: clear the saved selection automatically
        logger.info("Configured cookies file is missing (%s); clearing selection.", resolved)
        cfg["cookies_file"] = None
        try:
            _write_user_config(cfg)
        except OSError as exc:
            logger.warning("Failed to clear missing cookies selection in %s: %s", USER_CONFIG_FILE, exc)
        return None


def get_cookies_file() -> str | None:
    """Return the active user-selected Netscape cookies.txt path if it exists on disk."""
    return get_configured_cookies_path()


def _extra_bin_dirs() -> list[Path]:
    dirs = [get_bundle_dir() / "bin"]
    if getattr(sys, "frozen", False):
        dirs.append(Path(sys.executable).resolve().parent / "bin")
        dirs.append(Path(sys.executable).resolve().parent)
    return dirs


def find_ffmpeg_dir() -> str | None:
    """Locate the directory containing ffmpeg (and ffprobe) in bundle, PATH, or Windows install dirs."""
    for bin_dir in _extra_bin_dirs():
        if (bin_dir / "ffmpeg.exe").is_file() or (bin_dir / "ffmpeg").is_file():
            return str(bin_dir.resolve())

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
        exe_name = f"{runtime}.exe" if sys.platform == "win32" else runtime
        found: str | None = None
        for bin_dir in _extra_bin_dirs():
            candidate = bin_dir / exe_name
            if candidate.is_file():
                found = str(candidate.resolve())
                break
        if not found:
            found = shutil.which(runtime)
        if found:
            runtimes[runtime] = {"path": found}
    return runtimes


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
            "Open Settings and select your exported cookies.txt file."
        )
    if "age-restricted" in lowered or "confirm your age" in lowered or "inappropriate for some users" in lowered:
        return "This media is age-restricted and requires a signed-in cookies.txt file in Settings."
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
        return "YouTube denied stream access (HTTP 403). Try refreshing your cookies.txt in Settings."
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

    return fallback or "Could not process this YouTube link. Please try again."


def sanitize_and_log_error(
    exc: Exception,
    context: str,
    fallback: str | None = None,
) -> str:
    """Log the full unfiltered error + traceback to the terminal and return a sanitized UI message."""
    raw_clean = ANSI_ESCAPE_RE.sub("", str(exc)).strip()
    logger.error("%s: %s", context, raw_clean or repr(exc), exc_info=exc)
    return format_ytdlp_error(exc, fallback=fallback)
