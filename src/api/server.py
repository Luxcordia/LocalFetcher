"""
FastAPI REST API for Chrome extension integration.
ZERO imports from UI frameworks.
"""

import logging
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger("localfetcher.api")


class DownloadRequest(BaseModel):
    """Pydantic model for POST /api/v1/download."""

    url: str
    format_preset: str = "Best MP4"


def _api_download_worker(
    database: Any,
    downloader: Any,
    record_id: int,
    url: str,
    format_preset: dict[str, Any],
    output_folder: Path,
) -> None:
    """Background download worker for API requests."""
    try:
        database.update_status(record_id, "downloading")

        success = downloader.download(
            url=url,
            output_dir=output_folder,
            format_preset=format_preset,
        )

        if success:
            database.update_status(record_id, "completed", file_path=str(output_folder))
        else:
            database.update_status(record_id, "failed", error_message="Download failed")

    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as exc:  # noqa: BLE001  # last-resort guard so a worker crash is recorded
        try:
            database.update_status(
                record_id,
                "failed",
                error_message=f"Worker crash: {type(exc).__name__}",
            )
        except Exception:  # noqa: BLE001, S110  # status update is best effort
            pass


def create_app(
    database: Any,
    downloader: Any,
    format_presets: dict[str, dict[str, Any]],
    output_folder: Path,
) -> FastAPI:
    """Application factory. Receives all dependencies via injection."""
    app = FastAPI(title="LocalFetcher API", version="1.0.0")

    # CORS — required for Chrome extension to POST from any webpage origin
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["POST", "GET", "OPTIONS"],
        allow_headers=["*"],
    )

    # Store dependencies on app state
    app.state.database = database
    app.state.downloader = downloader
    app.state.format_presets = format_presets
    app.state.output_folder = output_folder

    @app.post("/api/v1/download", status_code=202)
    async def download(
        payload: DownloadRequest,
        request: Request,
        background_tasks: BackgroundTasks,
    ) -> dict[str, Any]:
        """Accept a download request and process it in the background."""
        db = request.app.state.database
        dl = request.app.state.downloader
        presets = request.app.state.format_presets
        out_folder: Path = request.app.state.output_folder

        # Validate URL is not empty
        cleaned_url = payload.url.strip()
        if not cleaned_url:
            raise HTTPException(status_code=400, detail="URL must not be empty")

        # Validate format preset
        preset = presets.get(payload.format_preset)
        if preset is None:
            valid_keys = list(presets.keys())
            raise HTTPException(
                status_code=400,
                detail=f"Invalid format_preset: {payload.format_preset!r}. "
                f"Valid options: {valid_keys}",
            )

        # Insert pending record
        record_id: int = db.insert_download(
            url=cleaned_url, title="API download", format=payload.format_preset
        )

        # Schedule background download
        background_tasks.add_task(
            _api_download_worker,
            database=db,
            downloader=dl,
            record_id=record_id,
            url=cleaned_url,
            format_preset=preset,
            output_folder=out_folder,
        )

        return {"record_id": record_id, "status": "accepted"}

    @app.get("/api/v1/status/{record_id}")
    async def status(record_id: int, request: Request) -> dict[str, Any]:
        """Check the status of a download by record ID."""
        db = request.app.state.database
        record = db.get_by_id(record_id)

        if record is None:
            raise HTTPException(status_code=404, detail="Record not found")

        return {
            "id": record.id,
            "url": record.url,
            "title": record.title,
            "format": record.format,
            "status": record.status,
            "file_path": record.file_path,
            "timestamp": record.timestamp,
            "error_message": record.error_message,
        }

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Catch unexpected errors and return a clean 500 response."""
        logger.error("Unhandled API error: %s: %s", type(exc).__name__, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return app


def create_standalone_app() -> FastAPI:
    """Create a standalone FastAPI app for running outside the GUI (e.g. uvicorn CLI).

    Initializes its own database, downloader, and config — no Tk dependency.
    """
    from src.config import (
        DB_PATH,
        DEFAULT_OUTPUT_FOLDER,
        FORMAT_PRESETS,
        ensure_directories,
    )
    from src.core.downloader import YtDlpWrapper
    from src.db.database import DownloadDatabase

    ensure_directories()
    return create_app(
        database=DownloadDatabase(DB_PATH),
        downloader=YtDlpWrapper(),
        format_presets=FORMAT_PRESETS,
        output_folder=DEFAULT_OUTPUT_FOLDER,
    )
