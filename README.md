# LocalFetcher v1.0

A secure, professional-grade local video extraction desktop application with a built-in REST API and Chrome browser extension.

## Features

- **Desktop GUI** — Dark-themed CustomTkinter interface with progress tracking and download history
- **Local REST API** — FastAPI server (port 8081) for programmatic access and automation
- **Chrome Extension** — One-click browser extension sends the current tab URL to LocalFetcher
- **Background Downloads** — Non-blocking downloads via FastAPI BackgroundTasks and threaded GUI workers
- **SQLite Persistence** — Full download history with status tracking
- **5 Format Presets** — Best MP4, MP3 Audio, WAV Audio, Video Only, Forensic Raw
- **Security Hardened** — No shell execution, strict URL validation, path traversal prevention, private IP blocking

## Installation

### Prerequisites

- **Python 3.9+**
- **FFmpeg** — Required by yt-dlp for media processing. Install via:
  - Windows: `winget install FFmpeg` or download from [ffmpeg.org](https://ffmpeg.org/download.html)
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`

### Setup

```bash
git clone https://github.com/Luxcordia/LocalFetcher.git
cd LocalFetcher

python -m venv venv
source venv/bin/activate    # macOS/Linux
# or
venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### Run the Application

```bash
python src/main.py
# or
python -m src.main
```

This launches both the GUI window and the local API server on `http://127.0.0.1:8081`.

## REST API

The built-in FastAPI server starts automatically with the desktop app.

### Trigger a Download

```bash
curl -X POST http://127.0.0.1:8081/api/v1/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=VIDEO_ID", "format_preset": "Best MP4"}'
```

**Response** (202 Accepted):
```json
{"record_id": 1, "status": "accepted"}
```

### Check Download Status

```bash
curl http://127.0.0.1:8081/api/v1/status/1
```

**Response** (200):
```json
{"id": 1, "url": "...", "status": "completed", "title": "...", "format": "Best MP4", "file_path": "...", "timestamp": "...", "error_message": null}
```

### Available Format Presets

`"Best MP4"` (default), `"MP3 Audio"`, `"WAV Audio"`, `"Video Only"`, `"Forensic Raw"`

## Chrome Extension Setup

1. Open `chrome://extensions` in Chrome
2. Enable **Developer mode** (toggle in top-right corner)
3. Click **Load unpacked**
4. Select the `extension/` directory from this repository
5. Navigate to any video page, click the LocalFetcher icon, select a format, and hit **Send to LocalFetcher**

The extension communicates with the local API on `127.0.0.1:8081` — the desktop app must be running.

## Architecture

```
src/
  api/server.py      FastAPI app factory + REST endpoints
  core/downloader.py  yt-dlp wrapper with security validation
  db/database.py      SQLite CRUD operations
  ui/app.py           CustomTkinter GUI
  config.py           Configuration constants
  main.py             Entry point (launches GUI + API)

extension/
  manifest.json       Chrome Manifest V3
  popup.html          Extension popup UI
  popup.js            Tab URL capture + API communication
```

**Layer separation**: UI, Core, DB, and API layers have zero cross-imports. All dependencies are injected via `main.py`.

## Security

To report a vulnerability, see [SECURITY.md](SECURITY.md). Please do not open a public issue for it.

- **No shell execution** — Exclusively uses the `yt_dlp.YoutubeDL()` Python API. No `subprocess`, `os.system`, or `Popen` anywhere in the codebase.
- **Strict URL validation** — Multi-layer defense: `urlparse()` structural checks, http/https scheme whitelist, private/loopback IP blocking via `ipaddress` module, shell metacharacter rejection (raw and URL-encoded).
- **Path traversal prevention** — Output paths validated via `Path.resolve()` with base-directory prefix check. Blocks POSIX and Windows traversal attempts.
- **SQLite thread safety** — Connection-per-call pattern prevents file-lock errors. All CRUD methods catch `sqlite3.Error` with graceful degradation.
- **Thread-safe download guard** — `threading.Lock` prevents race conditions. Background threads wrapped in try/except with automatic UI recovery.
- **CORS restricted to localhost** — API binds to `127.0.0.1` only. Not network-accessible.

## Development

### Run Tests

```bash
pytest tests/ -v
```

95 tests across 6 modules:

| Module | Tests | Coverage |
|--------|-------|----------|
| `test_api.py` | 12 | REST endpoints, CORS, validation |
| `test_db.py` | 6 | SQLite CRUD, record lifecycle |
| `test_downloader.py` | 15 | URL validation, path security, download mocking |
| `test_battery_db.py` | 15 | SQL injection, 5KB strings, unicode, concurrency |
| `test_battery_downloader.py` | 40 | Private IPs, encoded metacharacters, protocol blocking |
| `test_battery_gui.py` | 7 | Rapid clicks, 100-record stress, widget survival |

### Lint and Type Check

```bash
ruff check .
mypy src/ --strict
```

## License

[MIT License](LICENSE)
