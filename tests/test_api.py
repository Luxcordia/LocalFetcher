"""
Unit tests for FastAPI REST API.
Uses FastAPI TestClient with mocked DB/downloader — no Tk window needed.
"""

from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock

import pytest
from starlette.testclient import TestClient

from src.api.server import create_app
from src.db.database import DownloadRecord


@pytest.fixture
def mock_db() -> MagicMock:
    db = MagicMock()
    db.insert_download.return_value = 42
    db.get_by_id.return_value = None
    return db


@pytest.fixture
def mock_downloader() -> MagicMock:
    return MagicMock()


@pytest.fixture
def presets() -> Dict[str, Dict[str, Any]]:
    return {
        "Best MP4": {
            "format": "bestvideo+bestaudio/best",
            "postprocessors": [],
            "merge_format": "mp4",
        },
        "MP3 Audio": {
            "format": "bestaudio/best",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}],
            "merge_format": None,
        },
    }


@pytest.fixture
def client(
    mock_db: MagicMock,
    mock_downloader: MagicMock,
    presets: Dict[str, Dict[str, Any]],
    tmp_path: Path,
) -> TestClient:
    app = create_app(
        database=mock_db,
        downloader=mock_downloader,
        format_presets=presets,
        output_folder=tmp_path,
    )
    return TestClient(app)


# --- POST /api/v1/download ---


def test_download_valid_returns_202(client: TestClient, mock_db: MagicMock) -> None:
    """Valid POST returns 202 with record_id."""
    resp = client.post(
        "/api/v1/download",
        json={
            "url": "https://www.youtube.com/watch?v=test",
            "format_preset": "Best MP4",
        },
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["record_id"] == 42
    assert data["status"] == "accepted"
    mock_db.insert_download.assert_called_once()


def test_download_default_format_returns_202(client: TestClient) -> None:
    """POST with only url uses default format_preset 'Best MP4'."""
    resp = client.post(
        "/api/v1/download",
        json={"url": "https://www.youtube.com/watch?v=test"},
    )
    assert resp.status_code == 202


def test_download_missing_url_returns_422(client: TestClient) -> None:
    """POST without url field returns 422 (Pydantic validation)."""
    resp = client.post("/api/v1/download", json={})
    assert resp.status_code == 422


def test_download_empty_url_returns_400(client: TestClient) -> None:
    """POST with empty url string returns 400."""
    resp = client.post(
        "/api/v1/download",
        json={"url": "", "format_preset": "Best MP4"},
    )
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()


def test_download_whitespace_url_returns_400(client: TestClient) -> None:
    """POST with whitespace-only url returns 400."""
    resp = client.post(
        "/api/v1/download",
        json={"url": "   ", "format_preset": "Best MP4"},
    )
    assert resp.status_code == 400


def test_download_invalid_format_returns_400(client: TestClient) -> None:
    """POST with invalid format_preset returns 400."""
    resp = client.post(
        "/api/v1/download",
        json={"url": "https://example.com/video", "format_preset": "Nonexistent"},
    )
    assert resp.status_code == 400
    assert "Invalid format_preset" in resp.json()["detail"]


def test_download_no_json_body_returns_422(client: TestClient) -> None:
    """POST with no JSON body returns 422."""
    resp = client.post(
        "/api/v1/download",
        content="not json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


# --- CORS ---


def test_cors_headers_present(client: TestClient) -> None:
    """CORS headers should be present on responses."""
    resp = client.post(
        "/api/v1/download",
        json={"url": "https://example.com/video"},
        headers={"Origin": "chrome-extension://abc123"},
    )
    assert resp.headers.get("access-control-allow-origin") == "*"


def test_cors_preflight_options(client: TestClient) -> None:
    """OPTIONS preflight should return 200 with CORS headers."""
    resp = client.options(
        "/api/v1/download",
        headers={
            "Origin": "chrome-extension://abc123",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"


# --- GET /api/v1/status/{record_id} ---


def test_status_not_found_returns_404(client: TestClient, mock_db: MagicMock) -> None:
    """GET status for nonexistent record returns 404."""
    mock_db.get_by_id.return_value = None
    resp = client.get("/api/v1/status/999")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


def test_status_found_returns_200(client: TestClient, mock_db: MagicMock) -> None:
    """GET status for existing record returns 200 with all fields."""
    mock_db.get_by_id.return_value = DownloadRecord(
        id=42,
        url="https://example.com/video",
        title="Test Video",
        format="Best MP4",
        status="completed",
        file_path="/downloads/test.mp4",
        timestamp="2026-03-18T00:00:00+00:00",
        error_message=None,
    )
    resp = client.get("/api/v1/status/42")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == 42
    assert data["url"] == "https://example.com/video"
    assert data["title"] == "Test Video"
    assert data["format"] == "Best MP4"
    assert data["status"] == "completed"
    assert data["file_path"] == "/downloads/test.mp4"
    assert data["timestamp"] == "2026-03-18T00:00:00+00:00"
    assert data["error_message"] is None


def test_status_correct_fields(client: TestClient, mock_db: MagicMock) -> None:
    """GET status response should contain exactly the expected keys."""
    mock_db.get_by_id.return_value = DownloadRecord(
        id=1,
        url="https://x.com",
        title="X",
        format="MP4",
        status="pending",
        file_path=None,
        timestamp="2026-01-01T00:00:00",
    )
    resp = client.get("/api/v1/status/1")
    data = resp.json()
    expected_keys = {
        "id",
        "url",
        "title",
        "format",
        "status",
        "file_path",
        "timestamp",
        "error_message",
    }
    assert set(data.keys()) == expected_keys
