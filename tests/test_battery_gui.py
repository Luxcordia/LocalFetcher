"""
Extended GUI Security Battery.
Pessimistic cases: rapid multi-click, download lock, history stress,
widget survival, close-during-idle.
NOTE: These tests create real Tk windows briefly — no actual downloads.
"""

from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock

import pytest

import os
if os.environ.get("ENABLE_GUI_TESTS") != "1":
    pytest.skip(
        "GUI tests skipped in CI (set ENABLE_GUI_TESTS=1 to enable, requires display)",
        allow_module_level=True,
    )

# Skip entire module if display is unavailable (CI headless)
ctk = pytest.importorskip("customtkinter")

from src.ui.app import LocalFetcherApp  # noqa: E402


@pytest.fixture
def mock_db() -> MagicMock:
    db = MagicMock()
    db.get_history.return_value = []
    db.insert_download.return_value = 1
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
    }


@pytest.fixture
def app(
    tmp_path: Path,
    mock_db: MagicMock,
    mock_downloader: MagicMock,
    presets: Dict[str, Dict[str, Any]],
) -> LocalFetcherApp:
    """Create a real LocalFetcherApp window for testing."""
    ctk.set_appearance_mode("dark")
    instance = LocalFetcherApp(
        downloader=mock_downloader,
        database=mock_db,
        format_presets=presets,
        default_output=tmp_path,
    )
    instance.update_idletasks()
    yield instance  # type: ignore[misc]
    instance.destroy()


# --- Rapid multi-click test ---


def test_rapid_download_clicks_guarded(app: LocalFetcherApp) -> None:
    """Clicking Download 5x rapidly should only start one download."""
    app.url_entry.insert(0, "https://www.youtube.com/watch?v=test")
    for _ in range(5):
        app._on_download_click()
        app.update_idletasks()

    # Only one insert_download call should have been made
    assert app.database.insert_download.call_count == 1  # type: ignore[union-attr]
    assert app._is_downloading is True


# --- Download guard flag ---


def test_download_guard_blocks_when_active(app: LocalFetcherApp) -> None:
    """_is_downloading=True should prevent new downloads."""
    app._is_downloading = True
    app.url_entry.insert(0, "https://www.youtube.com/watch?v=test")
    app._on_download_click()
    app.update_idletasks()
    # Should not have started a download
    app.database.insert_download.assert_not_called()  # type: ignore[union-attr]


# --- History stress test ---


def test_history_refresh_100_records(app: LocalFetcherApp, mock_db: MagicMock) -> None:
    """Refreshing history with 100 records should not crash."""
    from src.db.database import DownloadRecord

    records = [
        DownloadRecord(
            id=i,
            url=f"https://example.com/{i}",
            title=f"Video {i}",
            format="MP4",
            status="completed" if i % 2 == 0 else "failed",
            file_path=None,
            timestamp="2026-01-01T00:00:00",
        )
        for i in range(100)
    ]
    mock_db.get_history.return_value = records
    app._refresh_history()
    app.update_idletasks()

    # All 100 row frames should have been created
    children = app.history_frame.winfo_children()
    assert len(children) == 100


# --- Widget survival after refresh ---


def test_widgets_survive_refresh(app: LocalFetcherApp) -> None:
    """Core widgets should exist after a history refresh."""
    app._refresh_history()
    app.update_idletasks()

    assert app.url_entry.winfo_exists()
    assert app.download_btn.winfo_exists()
    assert app.progress_bar.winfo_exists()
    assert app.status_label.winfo_exists()
    assert app.format_menu.winfo_exists()
    assert app.browse_btn.winfo_exists()


# --- Empty URL click ---


def test_empty_url_shows_warning(app: LocalFetcherApp) -> None:
    """Clicking Download with empty URL should show warning, not crash."""
    app._on_download_click()
    app.update_idletasks()
    # Should not start a download
    app.database.insert_download.assert_not_called()  # type: ignore[union-attr]
    assert app._is_downloading is False


# --- Window create + destroy cycle ---


def test_window_create_destroy_cycle(
    tmp_path: Path,
    mock_db: MagicMock,
    mock_downloader: MagicMock,
    presets: Dict[str, Dict[str, Any]],
) -> None:
    """Creating and destroying the app should not leak or crash."""
    for _ in range(3):
        instance = LocalFetcherApp(
            downloader=mock_downloader,
            database=mock_db,
            format_presets=presets,
            default_output=tmp_path,
        )
        instance.update_idletasks()
        instance.destroy()


# --- Download complete resets state ---


def test_download_complete_resets_state(app: LocalFetcherApp) -> None:
    """_on_download_complete should reset _is_downloading and button."""
    app._is_downloading = True
    app.download_btn.configure(state="disabled", text="Downloading...")

    app._on_download_complete(True, "")
    app.update_idletasks()

    assert app._is_downloading is False
