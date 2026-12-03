"""System information and health diagnostics endpoints."""

from __future__ import annotations

import yt_dlp
from fastapi import APIRouter

from app.config import (
    APP_DESCRIPTION,
    APP_LICENSE,
    APP_NAME,
    APP_VERSION,
    DEFAULT_DOWNLOAD_DIR,
    DEVELOPER_INFO,
    find_ffmpeg_dir,
)
from app.schemas.media import DeveloperInfo, SystemInfoResponse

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
        download_dir=str(DEFAULT_DOWNLOAD_DIR),
    )

