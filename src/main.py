"""
Application entry point.

Run from project root:
    python src/main.py
    python -m src.main
"""

import sys
from pathlib import Path

# Ensure project root is on sys.path so 'src' package resolves
# regardless of how the script is invoked
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import logging  # noqa: E402
import threading  # noqa: E402

import customtkinter as ctk  # noqa: E402
import uvicorn  # noqa: E402

from src.ui.app import LocalFetcherApp  # noqa: E402
from src.core.downloader import YtDlpWrapper  # noqa: E402
from src.db.database import DownloadDatabase  # noqa: E402
from src.api.server import create_app  # noqa: E402
from src.config import (  # noqa: E402
    API_HOST,
    API_PORT,
    DB_PATH,
    DEFAULT_OUTPUT_FOLDER,
    FORMAT_PRESETS,
    ensure_directories,
)


def main() -> None:
    """Initialize and run the application."""
    ensure_directories()

    # Theme
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # Initialize layers
    database = DownloadDatabase(DB_PATH)
    downloader = YtDlpWrapper()

    # Start FastAPI server in daemon thread
    fastapi_app = create_app(
        database=database,
        downloader=downloader,
        format_presets=FORMAT_PRESETS,
        output_folder=DEFAULT_OUTPUT_FOLDER,
    )
    api_thread = threading.Thread(
        target=uvicorn.run,
        kwargs={
            "app": fastapi_app,
            "host": API_HOST,
            "port": API_PORT,
            "log_level": "warning",
        },
        daemon=True,
    )
    api_thread.start()
    logging.getLogger("localfetcher.api").info(
        "API server running on http://%s:%d", API_HOST, API_PORT
    )

    # Create and run GUI
    app = LocalFetcherApp(
        downloader=downloader,
        database=database,
        format_presets=FORMAT_PRESETS,
        default_output=DEFAULT_OUTPUT_FOLDER,
    )

    # Graceful shutdown
    def on_closing() -> None:
        app.destroy()

    app.protocol("WM_DELETE_WINDOW", on_closing)
    app.mainloop()


if __name__ == "__main__":
    main()
