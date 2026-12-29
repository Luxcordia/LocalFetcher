"""
Extended Database Security Battery.
Pessimistic cases: large strings, SQL injection, unicode, concurrent access, edge cases.
"""

import threading
from pathlib import Path

import pytest

from src.db.database import DownloadDatabase


@pytest.fixture
def db(tmp_path: Path) -> DownloadDatabase:
    return DownloadDatabase(tmp_path / "battery.db")


# --- Large string tests ---


def test_large_url_5kb(db: DownloadDatabase) -> None:
    """5KB+ URL should be stored and retrieved without truncation."""
    big_url = "https://example.com/" + "a" * 5000
    rid = db.insert_download(url=big_url, title="big", format="MP4")
    assert rid >= 1
    record = db.get_history(limit=1)[0]
    assert record.url == big_url


def test_large_title_5kb(db: DownloadDatabase) -> None:
    """5KB+ title should be stored and retrieved without truncation."""
    big_title = "T" * 5000
    rid = db.insert_download(url="https://example.com/x", title=big_title, format="MP4")
    assert rid >= 1
    record = db.get_history(limit=1)[0]
    assert record.title == big_title


# --- SQL injection tests ---


def test_sql_injection_url(db: DownloadDatabase) -> None:
    """SQL injection in URL field should be stored as literal text."""
    payload = "'; DROP TABLE downloads; --"
    rid = db.insert_download(url=payload, title="inject", format="MP4")
    assert rid >= 1
    # Table should still exist and record should be retrievable
    records = db.get_history()
    assert len(records) == 1
    assert records[0].url == payload


def test_sql_injection_title(db: DownloadDatabase) -> None:
    """SQL injection in title field should be stored as literal text."""
    payload = "Robert'); DROP TABLE downloads;--"
    rid = db.insert_download(url="https://example.com", title=payload, format="MP4")
    assert rid >= 1
    records = db.get_history()
    assert len(records) == 1
    assert records[0].title == payload


def test_sql_injection_format(db: DownloadDatabase) -> None:
    """SQL injection in format field should be stored as literal text."""
    payload = "MP4' OR '1'='1"
    rid = db.insert_download(url="https://example.com", title="test", format=payload)
    assert rid >= 1
    records = db.get_history()
    assert records[0].format == payload


# --- Unicode / emoji tests ---


def test_unicode_cjk_title(db: DownloadDatabase) -> None:
    """CJK characters in title should round-trip correctly."""
    title = "测试视频 テスト 테스트"
    rid = db.insert_download(url="https://example.com", title=title, format="MP4")
    assert rid >= 1
    assert db.get_history(limit=1)[0].title == title


def test_unicode_emoji_title(db: DownloadDatabase) -> None:
    """Emoji in title should round-trip correctly."""
    title = "My Video 🎬🔥💯"
    rid = db.insert_download(url="https://example.com", title=title, format="MP4")
    assert rid >= 1
    assert db.get_history(limit=1)[0].title == title


def test_unicode_rtl_title(db: DownloadDatabase) -> None:
    """RTL (Arabic/Hebrew) text in title should round-trip correctly."""
    title = "فيديو اختبار"
    rid = db.insert_download(url="https://example.com", title=title, format="MP4")
    assert rid >= 1
    assert db.get_history(limit=1)[0].title == title


# --- Concurrent access tests ---


def test_concurrent_inserts(tmp_path: Path) -> None:
    """Two database instances inserting concurrently should not corrupt data."""
    db_path = tmp_path / "concurrent.db"
    db1 = DownloadDatabase(db_path)
    db2 = DownloadDatabase(db_path)

    errors: list[str] = []

    def insert_batch(db: DownloadDatabase, prefix: str) -> None:
        try:
            for i in range(20):
                db.insert_download(
                    url=f"https://example.com/{prefix}/{i}",
                    title=f"{prefix} Video {i}",
                    format="MP4",
                )
        except Exception as e:  # noqa: BLE001  # collect any error for the assertion
            errors.append(str(e))

    t1 = threading.Thread(target=insert_batch, args=(db1, "A"))
    t2 = threading.Thread(target=insert_batch, args=(db2, "B"))
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    assert not errors, f"Concurrent insert errors: {errors}"
    records = db1.get_history(limit=100)
    assert len(records) == 40


# --- Edge case tests ---


def test_empty_string_url(db: DownloadDatabase) -> None:
    """Empty string URL should be insertable (validation is in downloader, not DB)."""
    rid = db.insert_download(url="", title="empty url", format="MP4")
    assert rid >= 1
    assert db.get_history(limit=1)[0].url == ""


def test_empty_string_title(db: DownloadDatabase) -> None:
    """Empty string title should be insertable."""
    rid = db.insert_download(url="https://example.com", title="", format="MP4")
    assert rid >= 1
    assert db.get_history(limit=1)[0].title == ""


def test_delete_nonexistent(db: DownloadDatabase) -> None:
    """Deleting a nonexistent record should not raise."""
    db.delete_download(99999)  # should be a no-op


def test_update_nonexistent(db: DownloadDatabase) -> None:
    """Updating a nonexistent record should not raise."""
    db.update_status(download_id=99999, status="completed")


def test_history_empty_db(db: DownloadDatabase) -> None:
    """get_history on empty DB returns empty list."""
    assert db.get_history() == []


def test_insert_returns_incrementing_ids(db: DownloadDatabase) -> None:
    """Sequential inserts should return incrementing IDs."""
    id1 = db.insert_download("https://a.com", "A", "MP4")
    id2 = db.insert_download("https://b.com", "B", "MP4")
    id3 = db.insert_download("https://c.com", "C", "MP4")
    assert id1 < id2 < id3
