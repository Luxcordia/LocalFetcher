"""
Unit tests for database module.
Uses in-memory SQLite to prevent filesystem I/O during testing.
"""

from pathlib import Path

import pytest

from src.db.database import DownloadDatabase, DownloadRecord


@pytest.fixture
def in_memory_db(tmp_path: Path) -> DownloadDatabase:
    """Fixture: Create in-memory SQLite database for testing."""
    db_path = tmp_path / "test_history.db"
    db = DownloadDatabase(db_path)
    return db


def test_insert_download(in_memory_db: DownloadDatabase) -> None:
    """Test inserting a new download record."""
    record_id = in_memory_db.insert_download(
        url="https://www.youtube.com/watch?v=test123",
        title="Test Video",
        format="Best MP4",
    )
    assert record_id >= 1

    history = in_memory_db.get_history()
    assert len(history) == 1
    assert history[0].url == "https://www.youtube.com/watch?v=test123"
    assert history[0].title == "Test Video"
    assert history[0].format == "Best MP4"
    assert history[0].status == "pending"


def test_get_history(in_memory_db: DownloadDatabase) -> None:
    """Test retrieving download history."""
    in_memory_db.insert_download("https://example.com/1", "Video 1", "Best MP4")
    in_memory_db.insert_download("https://example.com/2", "Video 2", "MP3 Audio")
    in_memory_db.insert_download("https://example.com/3", "Video 3", "WAV Audio")

    history = in_memory_db.get_history()
    assert len(history) == 3
    # Most recent first
    assert history[0].title == "Video 3"
    assert history[1].title == "Video 2"
    assert history[2].title == "Video 1"

    # Test limit
    limited = in_memory_db.get_history(limit=2)
    assert len(limited) == 2


def test_update_status(in_memory_db: DownloadDatabase) -> None:
    """Test updating download status."""
    record_id = in_memory_db.insert_download(
        url="https://example.com/test",
        title="Status Test",
        format="Best MP4",
    )

    in_memory_db.update_status(
        download_id=record_id,
        status="completed",
        file_path="/downloads/test.mp4",
    )

    history = in_memory_db.get_history()
    assert len(history) == 1
    assert history[0].status == "completed"
    assert history[0].file_path == "/downloads/test.mp4"
    assert history[0].error_message is None


def test_update_status_with_error(in_memory_db: DownloadDatabase) -> None:
    """Test updating download status with error message."""
    record_id = in_memory_db.insert_download(
        url="https://example.com/fail",
        title="Fail Test",
        format="Best MP4",
    )

    in_memory_db.update_status(
        download_id=record_id,
        status="failed",
        error_message="Video not found",
    )

    history = in_memory_db.get_history()
    assert history[0].status == "failed"
    assert history[0].error_message == "Video not found"


def test_delete_download(in_memory_db: DownloadDatabase) -> None:
    """Test deleting a download record."""
    record_id = in_memory_db.insert_download(
        url="https://example.com/delete",
        title="Delete Test",
        format="MP3 Audio",
    )

    in_memory_db.delete_download(record_id)

    history = in_memory_db.get_history()
    assert len(history) == 0


def test_download_record_repr() -> None:
    """Test DownloadRecord string representation."""
    record = DownloadRecord(
        id=1,
        url="https://example.com",
        title="Test",
        format="MP4",
        status="completed",
        file_path=None,
        timestamp="2026-03-18T00:00:00",
    )
    assert "Test" in repr(record)
    assert "completed" in repr(record)
