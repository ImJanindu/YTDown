"""Unit tests for YouTube and YouTube Music URL classification."""

from __future__ import annotations

import pytest

from app.services.url_detector import InvalidYouTubeURLError, detect_youtube_url


@pytest.mark.parametrize(
    ("url", "expected_kind", "expected_platform", "expected_playlist"),
    [
        ("https://www.youtube.com/watch?v=jNQXAC9IVRw", "video", "youtube", False),
        ("https://youtu.be/jNQXAC9IVRw", "video", "youtube", False),
        ("youtu.be/jNQXAC9IVRw", "video", "youtube", False),
        ("https://m.youtube.com/watch?v=jNQXAC9IVRw", "video", "youtube", False),
        ("https://www.youtube.com/shorts/abc123XYZ09", "video", "youtube", False),
        ("https://www.youtube.com/playlist?list=PL1234567890", "video_playlist", "youtube", True),
        ("https://music.youtube.com/watch?v=jNQXAC9IVRw", "music", "youtube_music", False),
        (
            "https://music.youtube.com/playlist?list=OLAK5uy_test123",
            "music_playlist",
            "youtube_music",
            True,
        ),
        (
            "https://music.youtube.com/browse/MPREb_testAlbum",
            "music_playlist",
            "youtube_music",
            True,
        ),
    ],
)
def test_detect_supported_urls(
    url: str,
    expected_kind: str,
    expected_platform: str,
    expected_playlist: bool,
) -> None:
    detected = detect_youtube_url(url)
    assert detected.media_kind == expected_kind
    assert detected.source_platform == expected_platform
    assert detected.is_playlist is expected_playlist


def test_detect_watch_url_with_playlist_context_switching() -> None:
    url = "https://music.youtube.com/watch?v=abc12345678&list=PL987654321"

    auto_detected = detect_youtube_url(url, scope="auto")
    assert auto_detected.media_kind == "music"
    assert auto_detected.is_playlist is False
    assert auto_detected.has_playlist_context is True
    assert auto_detected.playlist_url == "https://music.youtube.com/playlist?list=PL987654321"
    assert auto_detected.single_url == "https://music.youtube.com/watch?v=abc12345678"

    playlist_detected = detect_youtube_url(url, scope="playlist")
    assert playlist_detected.media_kind == "music_playlist"
    assert playlist_detected.is_playlist is True


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "   ",
        "https://vimeo.com/123456",
        "https://www.youtube.com/",
        "https://music.youtube.com/",
        "ftp://youtube.com/watch?v=abc",
    ],
)
def test_reject_invalid_urls(bad_url: str) -> None:
    with pytest.raises(InvalidYouTubeURLError):
        detect_youtube_url(bad_url)

