"""Pydantic schemas for media analysis, downloads, and real-time SSE events."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

MediaKind = Literal["video", "video_playlist", "music", "music_playlist"]
SourcePlatform = Literal["youtube", "youtube_music"]
FormatMode = Literal["video", "audio"]
AnalyzeScope = Literal["auto", "single", "playlist"]
DownloadStatus = Literal[
    "queued",
    "starting",
    "downloading",
    "processing",
    "completed",
    "cancelled",
    "error",
]


class DeveloperInfo(BaseModel):
    name: str
    github: str
    linkedin: str
    email: str
    repository: str


class SystemInfoResponse(BaseModel):
    app_name: str
    version: str
    description: str
    license: str
    developer: DeveloperInfo
    yt_dlp_version: str
    ffmpeg_available: bool
    ffmpeg_dir: str | None = None
    download_dir: str
    config_path: str
    cookies_configured: bool = False
    is_desktop: bool = False


class SettingsResponse(BaseModel):
    download_dir: str
    default_download_dir: str
    cookies_file: str | None = None
    cookies_file_exists: bool = False
    config_path: str
    is_desktop: bool = False


class SettingsUpdateRequest(BaseModel):
    download_dir: str | None = None
    cookies_file: str | None = None
    clear_cookies: bool = False


class BrowseDialogResponse(BaseModel):
    path: str | None = None


class OpenExternalRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)


class AnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=5, max_length=2048)
    scope: AnalyzeScope = "auto"


class VideoQualityOption(BaseModel):
    id: str
    label: str
    height: int
    fps: int | None = None
    ext: str = "mp4"
    estimated_size_bytes: int | None = None
    badge: str | None = None


class AudioQualityOption(BaseModel):
    id: str
    label: str
    bitrate_kbps: int
    ext: str = "mp3"
    estimated_size_bytes: int | None = None
    badge: str | None = None


class PlaylistEntry(BaseModel):
    index: int
    id: str
    title: str
    artist: str | None = None
    duration: int | None = None
    thumbnail: str | None = None
    url: str


class AnalyzeResponse(BaseModel):
    url: str
    normalized_url: str
    media_kind: MediaKind
    source_platform: SourcePlatform
    is_playlist: bool
    has_playlist_context: bool = False
    playlist_url: str | None = None
    single_url: str | None = None
    default_mode: FormatMode
    title: str
    uploader: str | None = None
    thumbnail: str | None = None
    duration: int | None = None
    item_count: int = 1
    video_qualities: list[VideoQualityOption] = Field(default_factory=list)
    audio_qualities: list[AudioQualityOption] = Field(default_factory=list)
    entries: list[PlaylistEntry] = Field(default_factory=list)


class DownloadRequest(BaseModel):
    url: str = Field(..., min_length=5, max_length=2048)
    format_type: FormatMode
    quality: str = Field(..., min_length=1, max_length=32)
    is_playlist: bool = False
    media_kind: MediaKind = "video"
    title: str | None = None
    selected_indices: list[int] | None = None


class DownloadStartResponse(BaseModel):
    job_id: str


class SkippedItem(BaseModel):
    index: int
    title: str
    reason: str


class DownloadProgressEvent(BaseModel):
    job_id: str
    status: DownloadStatus
    phase: str = ""
    is_playlist: bool = False
    media_kind: MediaKind = "video"
    playlist_title: str | None = None
    playlist_total: int = 1
    playlist_index: int = 1
    current_title: str = ""
    percent: float = 0.0
    overall_percent: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int | None = None
    speed_bytes_per_sec: float | None = None
    eta_seconds: int | None = None
    output_dir: str | None = None
    output_path: str | None = None
    output_filename: str | None = None
    final_size_bytes: int | None = None
    completed_count: int = 0
    failed_count: int = 0
    skipped_items: list[SkippedItem] = Field(default_factory=list)
    error_message: str | None = None

