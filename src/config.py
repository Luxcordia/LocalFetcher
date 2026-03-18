"""
Application configuration and constants.
"""

from pathlib import Path
from typing import Any, Dict

# Application
APP_NAME = "LocalFetcher"
APP_VERSION = "1.0.0"
DEFAULT_OUTPUT_FOLDER = Path.home() / "Downloads" / "LocalFetcher"

# Database
DB_PATH = Path.home() / ".localfetcher" / "history.db"

# API
API_HOST = "127.0.0.1"
API_PORT = 8081


def ensure_directories() -> None:
    """Create required directories. Call from main(), not at import time."""
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    except PermissionError as e:
        raise RuntimeError(
            f"Cannot create required directories: {e}. "
            f"Check permissions on {DB_PATH.parent} and {DEFAULT_OUTPUT_FOLDER}"
        ) from e
    except OSError as e:
        raise RuntimeError(f"Failed to create directories: {e}") from e


# Format presets
FORMAT_PRESETS: Dict[str, Dict[str, Any]] = {
    "Best MP4": {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    },
    "MP3 Audio": {
        "format": "bestaudio/best",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",
            }
        ],
        "merge_format": None,
    },
    "WAV Audio": {
        "format": "bestaudio/best",
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
        "merge_format": None,
    },
    "Video Only": {
        "format": "bestvideo",
        "postprocessors": [],
        "merge_format": None,
    },
    "Forensic Raw": {
        "format": "bestvideo,bestaudio",
        "postprocessors": [],
        "merge_format": None,
    },
}

# yt-dlp base options
YDL_BASE_OPTS: Dict[str, Any] = {
    "quiet": True,
    "no_warnings": True,
    "no_color": True,
    "writeinfojson": True,
    "writethumbnail": True,
    "no_continue": True,
}
