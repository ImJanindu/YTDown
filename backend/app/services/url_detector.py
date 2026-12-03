"""URL validation, normalization, and classification for YouTube and YouTube Music."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlparse

from app.schemas.media import AnalyzeScope, MediaKind, SourcePlatform

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}

YOUTUBE_MUSIC_HOSTS = {
    "music.youtube.com",
}

ALL_ALLOWED_HOSTS = YOUTUBE_HOSTS | YOUTUBE_MUSIC_HOSTS


class InvalidYouTubeURLError(ValueError):
    """Raised when the provided URL is not a supported YouTube or YouTube Music link."""


@dataclass(frozen=True)
class DetectedURL:
    original_url: str
    normalized_url: str
    source_platform: SourcePlatform
    media_kind: MediaKind
    is_playlist: bool
    has_playlist_context: bool
    video_id: str | None
    playlist_id: str | None
    single_url: str | None
    playlist_url: str | None


def _ensure_scheme(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if not cleaned:
        raise InvalidYouTubeURLError("Please paste a YouTube or YouTube Music link.")
    if "://" not in cleaned:
        cleaned = f"https://{cleaned}"
    return cleaned


def _extract_video_id(parsed_host: str, path: str, query: dict[str, list[str]]) -> str | None:
    segments = [seg for seg in path.split("/") if seg]

    if parsed_host in {"youtu.be", "www.youtu.be"}:
        return segments[0] if segments else None

    if "v" in query and query["v"]:
        return query["v"][0]

    if len(segments) >= 2 and segments[0] in {"shorts", "live", "embed", "v"}:
        return segments[1]

    return None


def _build_single_url(platform: SourcePlatform, video_id: str) -> str:
    base = "https://music.youtube.com" if platform == "youtube_music" else "https://www.youtube.com"
    return f"{base}/watch?{urlencode({'v': video_id})}"


def _build_playlist_url(platform: SourcePlatform, playlist_id: str) -> str:
    base = "https://music.youtube.com" if platform == "youtube_music" else "https://www.youtube.com"
    return f"{base}/playlist?{urlencode({'list': playlist_id})}"


def detect_youtube_url(raw_url: str, scope: AnalyzeScope = "auto") -> DetectedURL:
    """Validate and classify any YouTube or YouTube Music URL."""
    url_with_scheme = _ensure_scheme(raw_url)
    parsed = urlparse(url_with_scheme)

    if parsed.scheme not in {"http", "https"}:
        raise InvalidYouTubeURLError("Only HTTP and HTTPS YouTube links are supported.")

    host = (parsed.hostname or "").lower()
    if host not in ALL_ALLOWED_HOSTS:
        raise InvalidYouTubeURLError(
            "Unsupported link. Please paste a valid YouTube or YouTube Music URL."
        )

    platform: SourcePlatform = "youtube_music" if host in YOUTUBE_MUSIC_HOSTS else "youtube"
    query = parse_qs(parsed.query)
    path = parsed.path or ""
    segments = [seg for seg in path.split("/") if seg]

    video_id = _extract_video_id(host, path, query)
    playlist_id = query["list"][0] if "list" in query and query["list"] else None

    # YouTube Music browse pages (albums/playlists like music.youtube.com/browse/MPREb_...)
    is_ytm_browse = platform == "youtube_music" and len(segments) >= 2 and segments[0] == "browse"
    is_explicit_playlist_path = bool(segments and segments[0] == "playlist")

    if not video_id and not playlist_id and not is_ytm_browse:
        raise InvalidYouTubeURLError(
            "Could not find a video, song, or playlist in this YouTube link."
        )

    single_url = _build_single_url(platform, video_id) if video_id else None
    playlist_url: str | None = None
    if playlist_id:
        playlist_url = _build_playlist_url(platform, playlist_id)
    elif is_ytm_browse:
        playlist_url = url_with_scheme

    has_playlist_context = bool(playlist_url and single_url)

    # Determine effective playlist vs single mode based on URL structure and requested scope
    if is_explicit_playlist_path or is_ytm_browse or (playlist_id and not video_id):
        is_playlist = True
    elif scope == "playlist" and playlist_url:
        is_playlist = True
    elif scope == "single" and single_url:
        is_playlist = False
    else:
        # Both video_id and playlist_id exist in "auto" mode:
        # Default to single item (safe when copying a video URL that carries &list=...)
        # while surfacing has_playlist_context=True so the UI offers a 1-click Full Playlist switch.
        is_playlist = False

    if is_playlist:
        normalized_url = playlist_url or url_with_scheme
        media_kind: MediaKind = "music_playlist" if platform == "youtube_music" else "video_playlist"
    else:
        normalized_url = single_url or url_with_scheme
        media_kind = "music" if platform == "youtube_music" else "video"

    return DetectedURL(
        original_url=raw_url.strip(),
        normalized_url=normalized_url,
        source_platform=platform,
        media_kind=media_kind,
        is_playlist=is_playlist,
        has_playlist_context=has_playlist_context,
        video_id=video_id,
        playlist_id=playlist_id,
        single_url=single_url,
        playlist_url=playlist_url,
    )

