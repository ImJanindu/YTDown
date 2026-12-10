"""User settings persistence and native Windows Explorer picker endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import (
    BUILTIN_DEFAULT_DOWNLOAD_DIR,
    USER_CONFIG_FILE,
    get_configured_cookies_path,
    get_download_dir,
    is_desktop_mode,
    logger,
    save_user_config,
)
from app.schemas.media import BrowseDialogResponse, SettingsResponse, SettingsUpdateRequest
from app.services.dialogs import pick_cookies_file, pick_download_folder

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _build_settings_response() -> SettingsResponse:
    cookies_path = get_configured_cookies_path()
    return SettingsResponse(
        download_dir=str(get_download_dir()),
        default_download_dir=str(BUILTIN_DEFAULT_DOWNLOAD_DIR),
        cookies_file=cookies_path,
        cookies_file_exists=bool(cookies_path and Path(cookies_path).is_file()),
        config_path=str(USER_CONFIG_FILE),
        is_desktop=is_desktop_mode(),
    )


@router.get("", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    return _build_settings_response()


@router.put("", response_model=SettingsResponse)
async def update_settings(payload: SettingsUpdateRequest) -> SettingsResponse:
    try:
        update_cookies = payload.clear_cookies or (payload.cookies_file is not None)
        cookies_value = None if payload.clear_cookies else payload.cookies_file
        save_user_config(
            download_dir=payload.download_dir,
            cookies_file=cookies_value,
            update_cookies=update_cookies,
        )
        return _build_settings_response()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        logger.error("Failed to save settings: %s", exc, exc_info=exc)
        raise HTTPException(
            status_code=400,
            detail="Could not create or access the selected folder. Please choose another location.",
        ) from exc


@router.post("/browse-folder", response_model=BrowseDialogResponse)
async def browse_download_folder() -> BrowseDialogResponse:
    try:
        selected = await pick_download_folder(str(get_download_dir()))
        return BrowseDialogResponse(path=selected)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/browse-cookies", response_model=BrowseDialogResponse)
async def browse_cookies_file() -> BrowseDialogResponse:
    try:
        selected = await pick_cookies_file(get_configured_cookies_path())
        return BrowseDialogResponse(path=selected)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

