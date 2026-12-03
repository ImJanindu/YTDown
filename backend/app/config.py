"""Application configuration, developer metadata, and runtime dependency detection."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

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
    os.environ.get("YTDOWN_OUTPUT_DIR", str(Path.home() / "Downloads" / "YTDown"))
)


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
