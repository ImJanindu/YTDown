"""System information, health diagnostics, and safe external link opening endpoints."""

from __future__ import annotations

import webbrowser

import yt_dlp
from fastapi import APIRouter, HTTPException

from app.config import (
    APP_DESCRIPTION,
    APP_LICENSE,
    APP_NAME,
    APP_VERSION,
    DEVELOPER_INFO,
    USER_CONFIG_FILE,
    find_ffmpeg_dir,
    get_cookies_file,
    get_download_dir,
    is_desktop_mode,
)
from app.schemas.media import DeveloperInfo, OpenExternalRequest, SystemInfoResponse

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/info", response_model=SystemInfoResponse)
async def get_system_info() -> SystemInfoResponse:
    ffmpeg_dir = find_ffmpeg_dir()
    return SystemInfoResponse(
        app_name=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        license=APP_LICENSE,
        developer=DeveloperInfo(**DEVELOPER_INFO),
        yt_dlp_version=yt_dlp.version.__version__,
        ffmpeg_available=ffmpeg_dir is not None,
        ffmpeg_dir=ffmpeg_dir,
        download_dir=str(get_download_dir()),
        config_path=str(USER_CONFIG_FILE),
        cookies_configured=get_cookies_file() is not None,
        is_desktop=is_desktop_mode(),
    )


@router.post("/open-external")
async def open_external_url(payload: OpenExternalRequest) -> dict[str, bool]:
    target = payload.url.strip()
    if not (
        target.startswith("https://")
        or target.startswith("http://")
        or target.startswith("mailto:")
    ):
        raise HTTPException(status_code=400, detail="Unsupported external URL scheme.")
    webbrowser.open(target)
    return {"opened": True}
