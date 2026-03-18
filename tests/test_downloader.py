"""
Unit tests for core downloader module.
Uses mocking to avoid actual downloads.
"""

import pytest
from pathlib import Path
from typing import Dict, Any
from unittest.mock import patch, MagicMock
from src.core.downloader import YtDlpWrapper, validate_url, secure_output_path


@pytest.fixture
def downloader() -> YtDlpWrapper:
    """Fixture: Create YtDlpWrapper instance."""
    return YtDlpWrapper()


# --- URL Validation Tests ---


def test_url_validation_rejects_invalid(downloader: YtDlpWrapper) -> None:
    """Test that invalid URLs raise ValueError."""
    with pytest.raises(ValueError):
        downloader._validate_url("not a url")

    with pytest.raises(ValueError):
        downloader._validate_url("rm -rf /")

    with pytest.raises(ValueError):
        downloader._validate_url("ftp://example.com/file")


def test_url_validation_rejects_shell_metacharacters(
    downloader: YtDlpWrapper,
) -> None:
    """Test that URLs with shell metacharacters are rejected."""
    with pytest.raises(ValueError):
        downloader._validate_url("https://example.com/;rm -rf /")

    with pytest.raises(ValueError):
        downloader._validate_url("https://example.com/|cat /etc/passwd")

    with pytest.raises(ValueError):
        downloader._validate_url("https://example.com/&whoami")

    with pytest.raises(ValueError):
        downloader._validate_url("https://example.com/$HOME")

    with pytest.raises(ValueError):
        downloader._validate_url("https://example.com/`id`")


def test_url_validation_accepts_valid(downloader: YtDlpWrapper) -> None:
    """Test that valid URLs pass validation."""
    assert downloader._validate_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert downloader._validate_url("https://www.facebook.com/watch/?v=123")
    assert downloader._validate_url("http://example.com/video")


def test_validate_url_standalone() -> None:
    """Test the standalone validate_url function."""
    assert validate_url("https://youtube.com/watch?v=abc")
    with pytest.raises(ValueError):
        validate_url("not-a-url")


def test_url_validation_rejects_private_ips() -> None:
    """Test that private/loopback IPs are blocked."""
    with pytest.raises(ValueError, match="private/loopback"):
        validate_url("http://127.0.0.1/video")
    with pytest.raises(ValueError, match="private/loopback"):
        validate_url("http://192.168.1.1/video")
    with pytest.raises(ValueError, match="private/loopback"):
        validate_url("http://10.0.0.1/video")
    with pytest.raises(ValueError, match="blocked"):
        validate_url("http://localhost/video")


def test_url_validation_rejects_dangerous_schemes() -> None:
    """Test that non-http(s) schemes are rejected."""
    for scheme in ("mailto:", "data:", "javascript:", "file:", "ssh:", "ftp://"):
        with pytest.raises(ValueError):
            validate_url(f"{scheme}example.com/payload")


def test_url_validation_rejects_encoded_metacharacters() -> None:
    """Test that URL-encoded shell metacharacters are caught."""
    with pytest.raises(ValueError, match="URL-encoded forbidden"):
        validate_url("https://example.com/path%3brm")
    with pytest.raises(ValueError, match="URL-encoded forbidden"):
        validate_url("https://example.com/path%7ccat")
    with pytest.raises(ValueError, match="URL-encoded forbidden"):
        validate_url("https://example.com/path%26whoami")


def test_url_validation_rejects_empty() -> None:
    """Test that empty/whitespace URLs are rejected."""
    with pytest.raises(ValueError, match="empty"):
        validate_url("")
    with pytest.raises(ValueError, match="empty"):
        validate_url("   ")


# --- Path Security Tests ---


def test_secure_output_path_valid(tmp_path: Path) -> None:
    """Test secure path with valid filename."""
    result = secure_output_path(tmp_path, "video.mp4")
    assert str(result).startswith(str(tmp_path.resolve()))


def test_secure_output_path_traversal(tmp_path: Path) -> None:
    """Test secure path rejects directory traversal."""
    with pytest.raises(ValueError, match="Path traversal"):
        secure_output_path(tmp_path, "../../../etc/passwd")


# --- Build Options Tests ---


def test_build_ydl_opts(downloader: YtDlpWrapper, tmp_path: Path) -> None:
    """Test that ydl options are built correctly."""
    preset: Dict[str, Any] = {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    }
    opts = downloader._build_ydl_opts(tmp_path, preset)

    assert opts["format"] == "bestvideo+bestaudio/best"
    assert opts["merge_output_format"] == "mp4"
    assert "outtmpl" in opts
    assert opts["quiet"] is True


def test_build_ydl_opts_with_callback(downloader: YtDlpWrapper, tmp_path: Path) -> None:
    """Test that progress callback is attached to options."""
    callback = MagicMock()
    preset: Dict[str, Any] = {
        "format": "bestaudio/best",
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}],
        "merge_format": None,
    }
    opts = downloader._build_ydl_opts(tmp_path, preset, callback)

    assert "progress_hooks" in opts
    assert callback in opts["progress_hooks"]
    assert opts["postprocessors"] == preset["postprocessors"]
    assert "merge_output_format" not in opts


# --- Download Tests (Mocked) ---


@patch("src.core.downloader.yt_dlp.YoutubeDL")
def test_download_success(
    mock_ytdl: MagicMock, downloader: YtDlpWrapper, tmp_path: Path
) -> None:
    """Test successful download call (mocked)."""
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_ytdl.return_value.__exit__ = MagicMock(return_value=False)

    preset: Dict[str, Any] = {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    }
    callback = MagicMock()

    result = downloader.download(
        url="https://www.youtube.com/watch?v=test",
        output_dir=tmp_path,
        format_preset=preset,
        progress_callback=callback,
    )

    assert result is True
    mock_instance.download.assert_called_once_with(
        ["https://www.youtube.com/watch?v=test"]
    )
    callback.assert_called_with({"status": "finished"})


@patch("src.core.downloader.yt_dlp.YoutubeDL")
def test_download_failure_download_error(
    mock_ytdl: MagicMock, downloader: YtDlpWrapper, tmp_path: Path
) -> None:
    """Test download failure with DownloadError."""
    mock_instance = MagicMock()
    mock_instance.download.side_effect = Exception("Video not found")
    mock_ytdl.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_ytdl.return_value.__exit__ = MagicMock(return_value=False)

    preset: Dict[str, Any] = {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    }
    callback = MagicMock()

    result = downloader.download(
        url="https://www.youtube.com/watch?v=fail",
        output_dir=tmp_path,
        format_preset=preset,
        progress_callback=callback,
    )

    assert result is False
    callback.assert_called_once()
    call_args = callback.call_args[0][0]
    assert call_args["status"] == "error"


def test_download_invalid_url(downloader: YtDlpWrapper, tmp_path: Path) -> None:
    """Test download with invalid URL returns False."""
    preset: Dict[str, Any] = {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    }
    callback = MagicMock()

    result = downloader.download(
        url="not-a-valid-url",
        output_dir=tmp_path,
        format_preset=preset,
        progress_callback=callback,
    )

    assert result is False
    callback.assert_called_once()
    call_args = callback.call_args[0][0]
    assert call_args["status"] == "error"
