"""
Extended Downloader Security Battery.
Pessimistic cases: invalid protocols, edge URLs, encoded metacharacters,
path traversal, download-never-raises contract, forbidden import scan.
"""

import inspect
from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock

import pytest

from src.core import downloader as downloader_module
from src.core.downloader import YtDlpWrapper, validate_url, secure_output_path


@pytest.fixture
def dl() -> YtDlpWrapper:
    return YtDlpWrapper()


STANDARD_PRESET: Dict[str, Any] = {
    "format": "bestvideo+bestaudio/best",
    "postprocessors": [],
    "merge_format": "mp4",
}


# --- Invalid protocol tests ---


@pytest.mark.parametrize(
    "url",
    [
        "mailto:user@example.com",
        "data:text/html,<h1>hi</h1>",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "ssh://git@github.com/repo",
        "ftp://files.example.com/pub",
        "gopher://example.com/",
        "telnet://192.168.1.1",
    ],
)
def test_invalid_protocol_rejected(url: str) -> None:
    """Non-http(s) protocols must be rejected."""
    with pytest.raises(ValueError):
        validate_url(url)


# --- Edge URL lengths ---


def test_minimum_valid_url() -> None:
    """Shortest valid URL should pass."""
    assert validate_url("http://a.co")


def test_very_long_url() -> None:
    """2KB+ URL should still be validated (pass or fail on structure, not crash)."""
    long_url = "https://example.com/" + "x" * 2048
    # Should not crash — either passes or raises ValueError
    try:
        validate_url(long_url)
    except ValueError:
        pass  # acceptable


# --- URL-encoded metacharacter tests ---


@pytest.mark.parametrize(
    "encoded",
    ["%3b", "%3B", "%7c", "%7C", "%26", "%24", "%60", "%0a", "%0A", "%0d", "%0D"],
)
def test_url_encoded_metacharacters_blocked(encoded: str) -> None:
    """URL-encoded forbidden chars must be caught."""
    url = f"https://example.com/path{encoded}payload"
    with pytest.raises(ValueError, match="URL-encoded forbidden"):
        validate_url(url)


# --- Private IP / localhost blocking ---


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/video",
        "http://0.0.0.0/video",
        "http://192.168.0.1/video",
        "http://192.168.255.255/video",
        "http://10.0.0.1/video",
        "http://10.255.255.255/video",
        "http://172.16.0.1/video",
        "http://172.31.255.255/video",
        "http://localhost/video",
        "http://localhost./video",
    ],
)
def test_private_ip_blocked(url: str) -> None:
    """Private/loopback IPs and localhost must be blocked."""
    with pytest.raises(ValueError):
        validate_url(url)


# --- Path traversal tests ---


def test_path_traversal_posix(tmp_path: Path) -> None:
    """POSIX-style path traversal must be blocked."""
    with pytest.raises(ValueError, match="Path traversal"):
        secure_output_path(tmp_path, "../../../etc/passwd")


def test_path_traversal_windows(tmp_path: Path) -> None:
    """Windows-style path traversal must be blocked."""
    with pytest.raises(ValueError, match="Path traversal"):
        secure_output_path(tmp_path, "..\\..\\windows\\system32\\config")


def test_path_traversal_encoded(tmp_path: Path) -> None:
    """URL-encoded traversal should still be blocked (resolve handles it)."""
    # On most systems this resolves to a traversal attempt
    with pytest.raises(ValueError, match="Path traversal"):
        secure_output_path(tmp_path, "..%2F..%2Fetc%2Fpasswd/../../../etc/passwd")


def test_secure_path_normal(tmp_path: Path) -> None:
    """Normal filenames should work fine."""
    result = secure_output_path(tmp_path, "my_video.mp4")
    assert result.name == "my_video.mp4"
    assert str(result).startswith(str(tmp_path.resolve()))


# --- download() never-raises contract ---


def test_download_returns_false_on_invalid_url(
    dl: YtDlpWrapper, tmp_path: Path
) -> None:
    """download() must return False (not raise) on invalid URL."""
    cb = MagicMock()
    result = dl.download("not-a-url", tmp_path, STANDARD_PRESET, cb)
    assert result is False
    cb.assert_called_once()
    assert cb.call_args[0][0]["status"] == "error"


def test_download_returns_false_on_private_ip(dl: YtDlpWrapper, tmp_path: Path) -> None:
    """download() must return False on private IP URL."""
    cb = MagicMock()
    result = dl.download("http://127.0.0.1/video", tmp_path, STANDARD_PRESET, cb)
    assert result is False


def test_download_returns_false_on_bad_scheme(dl: YtDlpWrapper, tmp_path: Path) -> None:
    """download() must return False on non-http scheme."""
    cb = MagicMock()
    result = dl.download("ftp://example.com/file", tmp_path, STANDARD_PRESET, cb)
    assert result is False


def test_download_no_callback_does_not_crash(dl: YtDlpWrapper, tmp_path: Path) -> None:
    """download() with no callback must not crash on error."""
    result = dl.download("not-a-url", tmp_path, STANDARD_PRESET, None)
    assert result is False


# --- Forbidden import scan ---


def test_no_forbidden_imports_in_downloader() -> None:
    """downloader.py must not import subprocess, os.system, os.popen, or Popen."""
    source = inspect.getsource(downloader_module)
    for forbidden in ["subprocess", "os.system", "os.popen", "Popen"]:
        assert forbidden not in source, f"Forbidden import found: {forbidden}"
