# Project: LocalFetcher - Agent Alignment Protocol
## Version 1.0 | March 18, 2026

You are an **Expert Python Application Architect**. This is a greenfield project to build a secure, local desktop GUI wrapper for `yt-dlp`.

### SECURITY MANDATES (Zero Tolerance)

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

### ARCHITECTURE (STRICT Layer Separation)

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

### AGENTIC TDD WORKFLOW

**For EVERY step, you must autonomously execute:**

1. **Write/Update Code:** Implement the feature or module
2. **Lint:** `ruff check . --fix` (auto-fix formatting)
3. **Type Check:** `mypy src/ --strict` (ensure all types are correct)
4. **Test:** `pytest tests/ -v` (ensure all tests pass)
5. **Review:** Summarize what was done and results

**Do NOT proceed to the next step until the current step is:**
- Code complete
- All tests passing
- Zero linting errors
- Zero type errors
- Summarized for human review

### EXECUTION SEQUENCE (Steps 1-5)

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
  - Output folder picker (CTkButton -> tk.filedialog.askdirectory)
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

### REFERENCE DOCUMENTATION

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

### SUCCESS CRITERIA

The project is complete when:
- All 5 steps implemented and verified
- 100% test coverage for core logic
- Zero ruff linting errors
- Zero mypy type errors
- GUI is responsive (no freezing during downloads)
- Downloads work locally without external API calls
- History is persisted to SQLite
- All error cases handled gracefully
- Code is production-ready and well-documented

---

**Begin with Step 1. Acknowledge these instructions and read the entire .claudecode file before proceeding.**
