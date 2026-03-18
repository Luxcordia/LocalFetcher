# 🎬 LocalFetcher: Complete Greenfield Project Specification

**Version:** 1.0  
**Date:** March 18, 2026  
**Purpose:** Professional-grade local video extraction desktop application  
**Target Audience:** Claude Code (Anthropic) + Human Developers  

---

## 📋 Executive Summary

**LocalFetcher** is a secure, forensic-grade desktop application for video and audio extraction. It provides a modern GUI wrapper around `yt-dlp` with persistent history logging, thread-safe downloads, and zero shell execution.

**Key Characteristics:**
- **Local-only:** No cloud services. All processing happens on your machine.
- **Forensic-capable:** Preserves metadata, thumbnails, and raw streams for evidence retention.
- **Secure:** Input sanitization, path traversal prevention, no subprocess execution.
- **Professional:** Production-ready error handling, type hints, comprehensive tests.

---

## 🏗️ Architecture Overview

```
LocalFetcher/
├── src/
│   ├── main.py              # Entry point
│   ├── config.py            # Configuration & constants
│   ├── core/
│   │   ├── __init__.py
│   │   └── downloader.py    # yt-dlp wrapper (ZERO UI imports)
│   ├── ui/
│   │   ├── __init__.py
│   │   └── app.py           # CustomTkinter GUI (ZERO download logic)
│   └── db/
│       ├── __init__.py
│       └── database.py      # SQLite operations (typed)
├── tests/
│   ├── __init__.py
│   ├── test_downloader.py   # Mocked yt-dlp tests
│   └── test_db.py           # Database CRUD tests
├── requirements.txt         # Locked dependencies
├── pytest.ini              # Test configuration
├── .claudecode             # Agent alignment protocol
└── README.md               # User documentation
```

**Layer Separation (STRICT):**
- **UI Layer:** ZERO imports from `yt_dlp` or database. Only `customtkinter`.
- **Core Layer:** ZERO imports from UI frameworks. Only business logic and thread-safe callbacks.
- **Data Layer:** Typed SQLite CRUD operations. Self-contained.

---

## 🔐 Security Mandates (ZERO TOLERANCE)

### 1. No Shell Execution (CRITICAL)
```python
# ✅ CORRECT: Use yt-dlp Python API
with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    ydl.download([url])

# ❌ FORBIDDEN: Never use subprocess/os.system
os.system(f"yt-dlp {url}")              # SHELL INJECTION VULNERABILITY
subprocess.run(["yt-dlp", url])         # Adds unnecessary complexity
os.popen("yt-dlp ...")                  # DEPRECATED & INSECURE
```

### 2. Input Sanitization (URL Validation)
```python
import re

def validate_url(url: str) -> bool:
    """Ensure URL starts with http/https. Reject shell metacharacters."""
    pattern = re.compile(r"^https?://[\w\-\.]+\.\w+")
    if not pattern.match(url.strip()):
        raise ValueError(f"Invalid URL format: {url}")
    if any(char in url for char in [';', '|', '&', '$', '`', '\n']):
        raise ValueError(f"URL contains forbidden characters")
    return True
```

### 3. Path Security (Prevent Directory Traversal)
```python
from pathlib import Path

def secure_output_path(base_dir: str, filename: str) -> Path:
    """Resolve path safely to prevent ../../../etc/passwd attacks."""
    base = Path(base_dir).resolve()  # Resolve to absolute path
    # Ensure output stays within base_dir
    output = (base / filename).resolve()
    if not str(output).startswith(str(base)):
        raise ValueError("Path traversal attempt detected")
    return output
```

### 4. Error Handling (Never Crash the GUI)
```python
try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
except yt_dlp.utils.DownloadError as e:
    # yt-dlp-specific error (video private, 404, etc.)
    self.ui_callback({"status": "error", "message": str(e)})
except FileNotFoundError as e:
    # Output directory doesn't exist
    self.ui_callback({"status": "error", "message": f"Output folder not found: {e}"})
except Exception as e:
    # Catch-all for unexpected errors
    self.ui_callback({"status": "error", "message": f"Unknown error: {e}"})
```

---

## 📦 Phase 1: Project Scaffolding

### Step 1.1: Create Directory Structure

```bash
# macOS/Linux
mkdir -p LocalFetcher/{src/{core,ui,db},tests}
cd LocalFetcher

# Windows (PowerShell)
New-Item -ItemType Directory -Path LocalFetcher/src/core -Force
New-Item -ItemType Directory -Path LocalFetcher/src/ui -Force
New-Item -ItemType Directory -Path LocalFetcher/src/db -Force
New-Item -ItemType Directory -Path LocalFetcher/tests -Force
cd LocalFetcher
```

### Step 1.2: Create All Required Files

```bash
# Core application files
touch src/main.py src/config.py
touch src/core/__init__.py src/core/downloader.py
touch src/ui/__init__.py src/ui/app.py
touch src/db/__init__.py src/db/database.py

# Test files
touch tests/__init__.py tests/test_downloader.py tests/test_db.py

# Configuration files
touch requirements.txt pytest.ini .claudecode .gitignore README.md
```

### Step 1.3: Verify Structure

```bash
tree src/ tests/
# or
ls -la src/ tests/
```

---

## 📄 Phase 2: Core Configuration Files

### File: `requirements.txt`

```
yt-dlp>=2024.03.10
customtkinter>=5.2.2
pytest>=8.0.0
pytest-mock>=3.12.0
ruff>=0.3.0
mypy>=1.9.0
```

**Why these versions:**
- `yt-dlp>=2024.03.10`: Ensures modern API stability + security patches
- `customtkinter>=5.2.2`: Dark mode support + modern widgets
- `pytest>=8.0.0`: Latest test runner with better error reporting
- `pytest-mock>=3.12.0`: Mocking yt-dlp calls without actually downloading
- `ruff>=0.3.0`: Fast Python linter (catches security issues)
- `mypy>=1.9.0`: Static type checking (catches type errors at lint time, not runtime)

---

### File: `pytest.ini`

```ini
[pytest]
pythonpath = .
testpaths = tests
addopts = -v --tb=short --strict-markers
markers =
    unit: Unit tests (no external I/O)
    integration: Integration tests (may call external APIs, mocked)
```

**Explanation:**
- `pythonpath = .`: Allows `from src.core import downloader` instead of `from ..src.core`
- `testpaths = tests`: Only run files in `tests/` directory
- `addopts = -v --tb=short`: Verbose output, concise traceback format
- `markers`: Prevents warnings when using `@pytest.mark.unit` or `@pytest.mark.integration`

---

### File: `.claudecode`

**This file is read by Claude Code on initialization. It defines how the agent should behave.**

```markdown
# 🤖 Project: LocalFetcher - Agent Alignment Protocol
## Version 1.0 | March 18, 2026

You are an **Expert Python Application Architect**. This is a greenfield project to build a secure, local desktop GUI wrapper for `yt-dlp`.

### 🔐 SECURITY MANDATES (Zero Tolerance)

#### 1. NO SHELL EXECUTION
- FORBIDDEN: `os.system()`, `subprocess.run()`, `os.popen()`, `shlex.split()`
- REQUIRED: Use `yt_dlp.YoutubeDL()` context manager exclusively
- REASON: Prevents shell injection vulnerabilities

#### 2. INPUT SANITIZATION
- Validate all URLs with regex before passing to yt-dlp API
- Reject URLs containing shell metacharacters: `;`, `|`, `&`, `$`, `` ` ``, newlines
- Reject non-http(s) protocols

#### 3. PATH SECURITY
- Use `pathlib.Path.resolve()` on all output directories
- Prevent directory traversal attacks (`../../../etc/passwd`)
- Ensure output file stays within user-selected folder

#### 4. ERROR HANDLING
- Catch `yt_dlp.utils.DownloadError` explicitly
- Catch `FileNotFoundError`, `PermissionError`, `IOError`
- Never allow exceptions to crash the GUI
- Always display user-friendly error messages in UI

### 🏗️ ARCHITECTURE (STRICT Layer Separation)

**UI Layer (`src/ui/app.py`):**
- ZERO imports from `yt_dlp` or database modules
- Only: `customtkinter`, `pathlib.Path`, `threading`, `tkinter.filedialog`
- Responsibility: Render UI, handle user input, display progress
- Communication: Thread-safe callbacks to Core layer

**Core Layer (`src/core/downloader.py`):**
- ZERO imports from `customtkinter` or UI frameworks
- Only: `yt_dlp`, `pathlib`, `re`, `typing`, `threading`, `callback functions`
- Responsibility: Validate inputs, configure yt-dlp, execute downloads, emit progress
- Communication: Pure functions and callbacks (no UI state)

**Data Layer (`src/db/database.py`):**
- ZERO imports from UI or Core logic
- Only: `sqlite3`, `pathlib`, `typing`, `datetime`
- Responsibility: CRUD operations, schema management, history persistence
- Communication: Typed return values (no raw tuples or dicts)

### 🧪 AGENTIC TDD WORKFLOW

**For EVERY step, you must autonomously execute:**

1. **Write/Update Code:** Implement the feature or module
2. **Lint:** `ruff check . --fix` (auto-fix formatting)
3. **Type Check:** `mypy src/ --strict` (ensure all types are correct)
4. **Test:** `pytest tests/ -v` (ensure all tests pass)
5. **Review:** Summarize what was done and results

**Do NOT proceed to the next step until the current step is:**
- ✅ Code complete
- ✅ All tests passing
- ✅ Zero linting errors
- ✅ Zero type errors
- ✅ Summarized for human review

### 📋 EXECUTION SEQUENCE (Steps 1-5)

**Step 1: Database Module (`src/db/database.py`)**
- Create SQLite schema: `downloads` table with columns: id, url, title, format, status, file_path, timestamp, error_message
- Implement typed CRUD methods: `insert_download()`, `get_history()`, `update_status()`, `delete_download()`
- Write `tests/test_db.py` using an in-memory SQLite database
- Run linter, type checker, and tests autonomously

**Step 2: Core Downloader (`src/core/downloader.py`)**
- Implement `YtDlpWrapper` class with:
  - `__init__()`: Initialize base options dict
  - `_validate_url()`: Regex validation + security checks
  - `_build_ydl_opts()`: Merge base opts with format presets (MP4, MP3, Forensic, etc.)
  - `download()`: Main orchestration method that calls yt-dlp, handles errors, emits progress
- Implement progress_hook callback handler
- Write `tests/test_downloader.py` with mocked `yt_dlp.YoutubeDL` (use `@patch` decorator)
- Run full test suite autonomously

**Step 3: GUI Application (`src/ui/app.py`)**
- Build main window: `CustomTkinter.CTk`
- Widgets:
  - URL input field (CTkEntry)
  - Format selector dropdown (CTkOptionMenu: "Best MP4", "MP3 Audio", "WAV Audio", "Forensic Raw")
  - Output folder picker (CTkButton → tk.filedialog.askdirectory)
  - Progress bar (CTkProgressBar)
  - Download button (CTkButton)
  - Status label (CTkLabel)
  - History tab (CTkTabview showing past downloads from DB)
- Threading: Wrap downloads in `threading.Thread(daemon=True)` to prevent GUI freeze
- Thread-safe updates: Use `.after()` for UI updates from download thread
- Implement start/stop download controls

**Step 4: Application Entry Point (`src/main.py`)**
- Import and initialize database
- Create and run GUI app
- Clean up daemon threads on window close
- Add graceful shutdown handler

**Step 5: Configuration (`src/config.py`)**
- Define constants: default output folder, app title, version, format presets
- Define logging configuration
- Define yt-dlp base options dict

### 📚 REFERENCE DOCUMENTATION

**yt-dlp Python API:**
- GitHub: https://github.com/yt-dlp/yt-dlp
- Python API: Use `ydl_opts` dict with context manager
- Common Options: `format`, `outtmpl`, `progress_hooks`, `writeinfojson`, `no_continue`
- Error Handling: `yt_dlp.utils.DownloadError`

**CustomTkinter:**
- Official Docs: https://customtkinter.tomschimansky.com/documentation
- Key Classes: `CTk`, `CTkFrame`, `CTkLabel`, `CTkEntry`, `CTkButton`, `CTkOptionMenu`, `CTkProgressBar`, `CTkTabview`
- Theme: `ctk.set_appearance_mode("dark")`, `ctk.set_default_color_theme("blue")`

**Python Best Practices:**
- Type Hints: Use `def func(url: str, path: Path) -> bool:`
- Path Safety: Always use `pathlib.Path`, never `os.path.join()`
- Threading: Use `threading.Thread(target=func, daemon=True)` for background tasks
- Error Handling: Specific exception catching, never bare `except:`

### ✅ SUCCESS CRITERIA

The project is complete when:
- ✅ All 5 steps implemented and verified
- ✅ 100% test coverage for core logic
- ✅ Zero ruff linting errors
- ✅ Zero mypy type errors
- ✅ GUI is responsive (no freezing during downloads)
- ✅ Downloads work locally without external API calls
- ✅ History is persisted to SQLite
- ✅ All error cases handled gracefully
- ✅ Code is production-ready and well-documented

---

**Begin with Step 1. Acknowledge these instructions and read the entire .claudecode file before proceeding.**
```

---

### File: `.gitignore`

```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Project
history.db
history.db-journal
*.log
.DS_Store
```

---

### File: `README.md`

```markdown
# 🎬 LocalFetcher v1.0

A secure, professional-grade local video extraction desktop application.

## Quick Start

### Prerequisites
- Python 3.9+
- FFmpeg (system install)

### Installation

1. **Clone or extract the project:**
   ```bash
   cd LocalFetcher
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # macOS/Linux
   # or
   venv\Scripts\activate     # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python src/main.py
   ```

### Development

Run tests:
```bash
pytest tests/ -v
```

Lint code:
```bash
ruff check . --fix
```

Type check:
```bash
mypy src/ --strict
```

## Architecture

- **UI Layer:** CustomTkinter GUI (no download logic)
- **Core Layer:** yt-dlp wrapper with security validation
- **Data Layer:** SQLite history persistence

## Security

- ✅ No shell execution (Python API only)
- ✅ Input sanitization (URL regex validation)
- ✅ Path security (prevent directory traversal)
- ✅ Error handling (no GUI crashes)

## Supported Formats

- Best MP4 (video + audio merged)
- Audio only (MP3)
- Audio only (WAV)
- Video only (no audio)
- Forensic raw (separate streams for inspection)

## License

MIT License
```

---

## 📝 Phase 3: Skeleton Code Files

### File: `src/config.py`

```python
"""
Application configuration and constants.
"""
from pathlib import Path

# Application
APP_NAME = "LocalFetcher"
APP_VERSION = "1.0.0"
DEFAULT_OUTPUT_FOLDER = Path.home() / "Downloads" / "LocalFetcher"

# Database
DB_PATH = Path.home() / ".localfetcher" / "history.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Format presets
FORMAT_PRESETS = {
    "Best MP4": {
        "format": "bestvideo+bestaudio/best",
        "postprocessors": [],
        "merge_format": "mp4",
    },
    "MP3 Audio": {
        "format": "bestaudio/best",
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "0"}],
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
YDL_BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "no_color": True,
    "writeinfojson": True,
    "writethumbnail": True,
    "no_continue": True,
}
```

---

### File: `src/db/database.py` (Skeleton)

```python
"""
Database module for managing download history.
ZERO imports from UI or Core logic.
"""
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional
from datetime import datetime

class DownloadRecord:
    """Typed download record (prevents dict chaos)."""
    def __init__(self, id: int, url: str, title: str, format: str, 
                 status: str, file_path: Optional[str], timestamp: str, 
                 error_message: Optional[str] = None):
        self.id = id
        self.url = url
        self.title = title
        self.format = format
        self.status = status
        self.file_path = file_path
        self.timestamp = timestamp
        self.error_message = error_message

class DownloadDatabase:
    """SQLite CRUD operations for downloads."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_schema()
    
    def _init_schema(self) -> None:
        """Create downloads table if it doesn't exist."""
        # TODO for AI: CREATE TABLE IF NOT EXISTS downloads (...)
        pass
    
    def insert_download(self, url: str, title: str, format: str) -> int:
        """Insert new download record. Return record ID."""
        # TODO for AI: INSERT INTO downloads (...) VALUES (...)
        pass
    
    def get_history(self, limit: int = 50) -> List[DownloadRecord]:
        """Fetch recent downloads from history."""
        # TODO for AI: SELECT * FROM downloads ORDER BY timestamp DESC LIMIT ?
        pass
    
    def update_status(self, download_id: int, status: str, 
                      file_path: Optional[str] = None, 
                      error_message: Optional[str] = None) -> None:
        """Update download status (downloading, completed, failed)."""
        # TODO for AI: UPDATE downloads SET status=?, file_path=?, error_message=? WHERE id=?
        pass
    
    def delete_download(self, download_id: int) -> None:
        """Delete download record from history."""
        # TODO for AI: DELETE FROM downloads WHERE id=?
        pass
```

---

### File: `src/core/downloader.py` (Skeleton)

```python
"""
Core yt-dlp wrapper module.
ZERO imports from UI frameworks.
"""
import yt_dlp
import re
from pathlib import Path
from typing import Callable, Dict, Any, Optional
from src.config import YDL_BASE_OPTS

class YtDlpWrapper:
    """Secure wrapper around yt-dlp with input validation."""
    
    def __init__(self):
        self.base_opts: Dict[str, Any] = YDL_BASE_OPTS.copy()
    
    def _validate_url(self, url: str) -> bool:
        """
        Validate URL format and security.
        Raises ValueError if invalid.
        """
        # TODO for AI: Check regex, reject shell metacharacters
        pass
    
    def _build_ydl_opts(self, output_dir: Path, format_preset: Dict[str, Any], 
                        progress_callback: Optional[Callable[[dict], None]] = None) -> Dict[str, Any]:
        """Merge base options with format preset and callbacks."""
        # TODO for AI: Merge self.base_opts + format_preset + outtmpl + progress_hooks
        pass
    
    def download(self, url: str, output_dir: Path, format_preset: Dict[str, Any],
                 progress_callback: Optional[Callable[[dict], None]] = None) -> bool:
        """
        Execute download with yt-dlp.
        Returns True on success, False on failure.
        Exceptions are caught and passed to progress_callback.
        """
        try:
            self._validate_url(url)
            ydl_opts = self._build_ydl_opts(output_dir, format_preset, progress_callback)
            
            # TODO for AI: Use context manager with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # ydl.download([url])
            # Handle yt_dlp.utils.DownloadError separately
            
            return True
        except Exception as e:
            # TODO for AI: Call progress_callback with error status
            return False
```

---

### File: `src/ui/app.py` (Skeleton)

```python
"""
CustomTkinter GUI application.
ZERO imports from yt_dlp or database.
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
import threading
from typing import Optional

class LocalFetcherApp(ctk.CTk):
    """Main GUI application window."""
    
    def __init__(self, downloader, database):
        super().__init__()
        self.downloader = downloader
        self.database = database
        self.title("LocalFetcher v1.0")
        self.geometry("700x600")
        self.output_folder = Path.home() / "Downloads" / "LocalFetcher"
        self._build_ui()
    
    def _build_ui(self) -> None:
        """Build UI components."""
        # TODO for AI: Create CTkLabel, CTkEntry, CTkOptionMenu, CTkProgressBar, etc.
        pass
    
    def _on_download_click(self) -> None:
        """Handle download button click."""
        # TODO for AI: Validate URL, start download in separate thread
        pass
    
    def _download_worker(self, url: str, format_preset: Dict[str, Any]) -> None:
        """Background download worker. Runs in separate thread."""
        # TODO for AI: Call self.downloader.download() with progress_callback
        pass
    
    def _progress_callback(self, status: dict) -> None:
        """Thread-safe progress callback from download worker."""
        # TODO for AI: Use self.after() to update UI from thread-safe context
        pass
```

---

### File: `src/main.py` (Skeleton)

```python
"""
Application entry point.
"""
import customtkinter as ctk
from src.ui.app import LocalFetcherApp
from src.core.downloader import YtDlpWrapper
from src.db.database import DownloadDatabase
from src.config import DB_PATH, APP_NAME

def main():
    """Initialize and run the application."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # TODO for AI: Initialize database, downloader, app, and run
    pass

if __name__ == "__main__":
    main()
```

---

### File: `tests/test_db.py` (Skeleton)

```python
"""
Unit tests for database module.
Uses in-memory SQLite to prevent filesystem I/O during testing.
"""
import pytest
import sqlite3
from pathlib import Path
from src.db.database import DownloadDatabase, DownloadRecord

@pytest.fixture
def in_memory_db():
    """Fixture: Create in-memory SQLite database for testing."""
    # TODO for AI: Create DB at :memory: path
    yield db
    # Cleanup

def test_insert_download(in_memory_db):
    """Test inserting a new download record."""
    # TODO for AI: Call insert_download(), verify record created
    pass

def test_get_history(in_memory_db):
    """Test retrieving download history."""
    # TODO for AI: Insert 3 records, call get_history(), verify order and count
    pass

def test_update_status(in_memory_db):
    """Test updating download status."""
    # TODO for AI: Insert record, update status, verify change
    pass
```

---

### File: `tests/test_downloader.py` (Skeleton)

```python
"""
Unit tests for core downloader module.
Uses mocking to avoid actual downloads.
"""
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.core.downloader import YtDlpWrapper

@pytest.fixture
def downloader():
    """Fixture: Create YtDlpWrapper instance."""
    return YtDlpWrapper()

@patch("src.core.downloader.yt_dlp.YoutubeDL")
def test_download_success(mock_ytdl, downloader, tmp_path):
    """Test successful download call (mocked)."""
    mock_instance = MagicMock()
    mock_ytdl.return_value.__enter__.return_value = mock_instance
    
    # TODO for AI: Call downloader.download(), verify yt_dlp.YoutubeDL was called correctly
    pass

def test_url_validation_rejects_invalid(downloader):
    """Test that invalid URLs raise ValueError."""
    with pytest.raises(ValueError):
        downloader._validate_url("not a url")
    
    with pytest.raises(ValueError):
        downloader._validate_url("rm -rf /")

def test_url_validation_accepts_valid(downloader):
    """Test that valid URLs pass validation."""
    assert downloader._validate_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert downloader._validate_url("https://www.facebook.com/watch/?v=123")
```

---

## 🚀 Phase 4: Virtual Environment Setup & Execution

### Step 1: Create Virtual Environment

```bash
cd LocalFetcher

# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### Step 2: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Verify Installation

```bash
ruff --version
mypy --version
pytest --version
python -c "import customtkinter; print('CustomTkinter OK')"
python -c "import yt_dlp; print('yt-dlp OK')"
```

---

## 📋 Phase 5: Hand Off to Claude Code

Once you have completed Phases 1-4 and the skeleton files are in place, open a terminal inside the `LocalFetcher` directory and paste the following prompt into Claude Code:

---

### MASTER ORCHESTRATION PROMPT FOR CLAUDE CODE

```
<system_directive>
You are an Expert Python Application Architect. Your mission is to build "LocalFetcher", 
a secure, professional, production-ready desktop application for video extraction.

You are operating as an AUTONOMOUS AGENT. For EVERY step, you will:
1. Write/update code
2. Run ruff, mypy, and pytest autonomously
3. Verify all tests pass
4. Summarize your work before proceeding

DO NOT proceed to the next step until the current step is fully functional and verified.
</system_directive>

### 🏗️ Architecture & Security Enforcement

**CORE MANDATE:** Use ONLY the `yt_dlp` Python API. ZERO `subprocess` or `os.system`.

**Layer Separation (STRICT):**
- UI Layer: ZERO imports from `yt_dlp` or database. Only `customtkinter`.
- Core Layer: ZERO imports from UI. Only business logic, callbacks, and type hints.
- Data Layer: ZERO business logic. Only typed SQLite CRUD.

### 🧪 AGENTIC EXECUTION PROTOCOL

For EVERY step:
1. Write/update the code completely
2. Run: `ruff check . --fix`
3. Run: `mypy src/ --strict`
4. Run: `pytest tests/ -v`
5. Summarize and wait for confirmation

### 📋 THE 5-STEP PLAN

**STEP 1: Database Module (`src/db/database.py`)**
- Complete the `DownloadDatabase` class
- Schema: id, url, title, format, status, file_path, timestamp, error_message
- Methods: insert_download(), get_history(), update_status(), delete_download()
- Return typed `DownloadRecord` objects (not raw tuples)
- Write complete `tests/test_db.py` using :memory: database
- Run ALL tests autonomously and report status

**STEP 2: Core Downloader (`src/core/downloader.py`)**
- Complete the `YtDlpWrapper` class
- Methods: _validate_url(), _build_ydl_opts(), download()
- Validate URLs with regex (reject shell metacharacters)
- Build ydl_opts by merging base_opts + format_preset + outtmpl
- Handle `yt_dlp.utils.DownloadError` explicitly
- Use context manager: `with yt_dlp.YoutubeDL(ydl_opts) as ydl: ydl.download([url])`
- Implement progress_hook callback for real-time updates
- Write complete `tests/test_downloader.py` with mocked yt_dlp
- Run ALL tests autonomously and report status

**STEP 3: GUI Application (`src/ui/app.py`)**
- Build main window: `ctk.CTk`
- Widgets (CTkEntry, CTkOptionMenu, CTkProgressBar, CTkButton, CTkLabel, CTkTabview)
- Thread-safe background downloads: `threading.Thread(target=..., daemon=True)`
- UI updates from thread: Use `.after()` for thread-safe callbacks
- Format dropdown: Map to presets from config
- Output folder picker: Use `tk.filedialog.askdirectory()`
- Progress bar: Updated via callback from downloader
- History tab: Display past downloads from database
- No frozen GUI during downloads

**STEP 4: Application Entry Point (`src/main.py`)**
- Initialize theme: `ctk.set_appearance_mode("dark")`
- Initialize database: `DownloadDatabase(DB_PATH)`
- Initialize downloader: `YtDlpWrapper()`
- Create app: `LocalFetcherApp(downloader, database)`
- Run app: `app.mainloop()`
- Add graceful shutdown (cleanup threads)

**STEP 5: Configuration (`src/config.py`)**
- Already provided as skeleton; verify completeness
- Ensure all constants are used consistently

### ✅ SUCCESS CRITERIA

The project is complete when:
✅ All 5 steps implemented and verified
✅ 100% test coverage for core logic
✅ Zero ruff errors (`ruff check . --fix` succeeds)
✅ Zero mypy errors (`mypy src/ --strict` succeeds)
✅ All pytest tests pass (`pytest tests/ -v`)
✅ GUI is responsive (no freezing during downloads)
✅ Downloads work locally
✅ History persists to SQLite
✅ All errors handled gracefully (no crashes)

### 📚 REFERENCE LINKS

**yt-dlp Python API:** https://github.com/yt-dlp/yt-dlp
**CustomTkinter:** https://customtkinter.tomschimansky.com/documentation
**Python Type Hints:** https://docs.python.org/3/library/typing.html
**Threading Safety:** https://docs.python.org/3/library/threading.html

### 🎯 BEGIN NOW

1. Read the `.claudecode` file in this directory
2. Start with **STEP 1: Database Module**
3. Execute autonomously: write code → lint → type-check → test
4. Report results and wait for confirmation before Step 2

Acknowledge these instructions and begin STEP 1.
```

---

## 📞 Final Checklist

Before handing off to Claude:

- [ ] Directory structure created (`src/`, `tests/`, files in place)
- [ ] All configuration files populated (`requirements.txt`, `pytest.ini`, `.claudecode`)
- [ ] Skeleton code files created (all TODO comments in place)
- [ ] Virtual environment created and activated
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] `.claudecode` file is readable and complete
- [ ] You've tested that Python imports work: `python -c "import yt_dlp; import customtkinter"`
- [ ] You're ready to paste the MASTER ORCHESTRATION PROMPT into Claude Code

---

## 🎓 Why This Approach Works

1. **Phase 1-2:** Establish physical boundaries (files, folders, config) so Claude doesn't hallucinate structure.
2. **Phase 3:** Provide skeleton code with TODO comments so Claude knows exactly what to implement.
3. **Phase 4:** Test environment verified before Claude starts.
4. **Phase 5:** MASTER PROMPT with autonomous test execution prevents Claude from shipping untested code.

The `.claudecode` file acts as a **persistent agent alignment protocol**—Claude reads it every initialization and stays compliant with security mandates and architecture.

---

**You are now ready to hand this entire specification to Claude Code. Good luck!** 🚀
