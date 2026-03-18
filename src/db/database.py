"""
Database module for managing download history.
ZERO imports from UI or Core logic.
"""

import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timezone


class DownloadRecord:
    """Typed download record (prevents dict chaos)."""

    def __init__(
        self,
        id: int,
        url: str,
        title: str,
        format: str,
        status: str,
        file_path: Optional[str],
        timestamp: str,
        error_message: Optional[str] = None,
    ) -> None:
        self.id = id
        self.url = url
        self.title = title
        self.format = format
        self.status = status
        self.file_path = file_path
        self.timestamp = timestamp
        self.error_message = error_message

    def __repr__(self) -> str:
        return (
            f"DownloadRecord(id={self.id}, title={self.title!r}, "
            f"status={self.status!r})"
        )


class DownloadDatabase:
    """SQLite CRUD operations for downloads."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a new connection to the database."""
        return sqlite3.connect(str(self.db_path))

    def _init_schema(self) -> None:
        """Create downloads table if it doesn't exist."""
        conn = self._get_connection()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS downloads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    title TEXT NOT NULL,
                    format TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    file_path TEXT,
                    timestamp TEXT NOT NULL,
                    error_message TEXT
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def insert_download(self, url: str, title: str, format: str) -> int:
        """Insert new download record. Return record ID. Raises on DB error."""
        timestamp = datetime.now(timezone.utc).isoformat()
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """
                INSERT INTO downloads (url, title, format, status, timestamp)
                VALUES (?, ?, ?, 'pending', ?)
                """,
                (url, title, format, timestamp),
            )
            conn.commit()
            return cursor.lastrowid or 0
        except sqlite3.Error:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_history(self, limit: int = 50) -> List[DownloadRecord]:
        """Fetch recent downloads from history. Returns empty list on DB error."""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """
                SELECT id, url, title, format, status, file_path,
                       timestamp, error_message
                FROM downloads
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            )
            rows = cursor.fetchall()
            return [
                DownloadRecord(
                    id=row[0],
                    url=row[1],
                    title=row[2],
                    format=row[3],
                    status=row[4],
                    file_path=row[5],
                    timestamp=row[6],
                    error_message=row[7],
                )
                for row in rows
            ]
        except sqlite3.Error:
            return []
        finally:
            conn.close()

    def get_by_id(self, download_id: int) -> Optional[DownloadRecord]:
        """Fetch a single download record by ID. Returns None if not found or on DB error."""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """
                SELECT id, url, title, format, status, file_path,
                       timestamp, error_message
                FROM downloads
                WHERE id = ?
                """,
                (download_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return DownloadRecord(
                id=row[0],
                url=row[1],
                title=row[2],
                format=row[3],
                status=row[4],
                file_path=row[5],
                timestamp=row[6],
                error_message=row[7],
            )
        except sqlite3.Error:
            return None
        finally:
            conn.close()

    def update_status(
        self,
        download_id: int,
        status: str,
        file_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Update download status (downloading, completed, failed). Silently ignores DB errors."""
        conn = self._get_connection()
        try:
            conn.execute(
                """
                UPDATE downloads
                SET status = ?, file_path = ?, error_message = ?
                WHERE id = ?
                """,
                (status, file_path, error_message, download_id),
            )
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
        finally:
            conn.close()

    def delete_download(self, download_id: int) -> None:
        """Delete download record from history. Silently ignores DB errors."""
        conn = self._get_connection()
        try:
            conn.execute(
                "DELETE FROM downloads WHERE id = ?",
                (download_id,),
            )
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
        finally:
            conn.close()
