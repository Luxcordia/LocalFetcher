"""
CustomTkinter GUI application.
ZERO imports from yt_dlp or database.
"""

import threading
from pathlib import Path
from tkinter import filedialog
from typing import Any

import customtkinter as ctk  # type: ignore[import-untyped]


class LocalFetcherApp(ctk.CTk):  # type: ignore[misc]
    """Main GUI application window."""

    def __init__(
        self,
        downloader: Any,
        database: Any,
        format_presets: dict[str, dict[str, Any]],
        default_output: Path,
    ) -> None:
        super().__init__()
        self.downloader = downloader
        self.database = database
        self.format_presets = format_presets
        self.title("LocalFetcher v1.0")
        self.geometry("700x600")
        self.minsize(600, 500)
        self.output_folder = default_output
        self.output_folder.mkdir(parents=True, exist_ok=True)
        self._is_downloading = False
        self._download_lock = threading.Lock()
        self._build_ui()
        self._refresh_history()

    def _build_ui(self) -> None:
        """Build UI components."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)

        # --- Header ---
        header = ctk.CTkLabel(
            self,
            text="LocalFetcher v1.0",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        header.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="w")

        # --- URL Input Frame ---
        url_frame = ctk.CTkFrame(self)
        url_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        url_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(url_frame, text="URL:").grid(
            row=0, column=0, padx=(10, 5), pady=10
        )
        self.url_entry = ctk.CTkEntry(
            url_frame, placeholder_text="Paste video URL here..."
        )
        self.url_entry.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="ew")

        # --- Options Frame ---
        options_frame = ctk.CTkFrame(self)
        options_frame.grid(row=2, column=0, padx=20, pady=5, sticky="ew")
        options_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(options_frame, text="Format:").grid(
            row=0, column=0, padx=(10, 5), pady=10
        )
        format_names = list(self.format_presets.keys())
        self.format_var = ctk.StringVar(value=format_names[0])
        self.format_menu = ctk.CTkOptionMenu(
            options_frame,
            variable=self.format_var,
            values=format_names,
        )
        self.format_menu.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="w")

        ctk.CTkLabel(options_frame, text="Output:").grid(
            row=1, column=0, padx=(10, 5), pady=(0, 10)
        )
        self.output_label = ctk.CTkLabel(
            options_frame,
            text=str(self.output_folder),
            anchor="w",
        )
        self.output_label.grid(row=1, column=1, padx=(0, 5), pady=(0, 10), sticky="ew")
        self.browse_btn = ctk.CTkButton(
            options_frame,
            text="Browse",
            width=80,
            command=self._on_browse_click,
        )
        self.browse_btn.grid(row=1, column=2, padx=(0, 10), pady=(0, 10))

        # --- Download Button & Progress ---
        action_frame = ctk.CTkFrame(self)
        action_frame.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)

        self.download_btn = ctk.CTkButton(
            action_frame,
            text="Download",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self._on_download_click,
        )
        self.download_btn.grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(action_frame)
        self.progress_bar.grid(row=1, column=0, padx=10, pady=(0, 5), sticky="ew")
        self.progress_bar.set(0)

        # --- Status Label ---
        self.status_label = ctk.CTkLabel(
            self, text="Ready", anchor="w", text_color="gray"
        )
        self.status_label.grid(row=4, column=0, padx=20, pady=(0, 5), sticky="ew")

        # --- History Tab ---
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=5, column=0, padx=20, pady=(5, 15), sticky="nsew")
        self.tabview.add("History")

        self.history_frame = ctk.CTkScrollableFrame(self.tabview.tab("History"))
        self.history_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.history_frame.grid_columnconfigure(0, weight=1)

    def _on_browse_click(self) -> None:
        """Open folder picker dialog."""
        folder = filedialog.askdirectory(
            initialdir=str(self.output_folder),
            title="Select Output Folder",
        )
        if folder:
            self.output_folder = Path(folder)
            self.output_label.configure(text=str(self.output_folder))

    def _on_download_click(self) -> None:
        """Handle download button click."""
        with self._download_lock:
            if self._is_downloading:
                return
            self._is_downloading = True

        url = self.url_entry.get().strip()
        if not url:
            with self._download_lock:
                self._is_downloading = False
            self._set_status("Please enter a URL", "orange")
            return

        format_name = self.format_var.get()
        format_preset = self.format_presets.get(format_name)
        if format_preset is None:
            with self._download_lock:
                self._is_downloading = False
            self._set_status("Invalid format selected", "orange")
            return

        self.download_btn.configure(state="disabled", text="Downloading...")
        self.progress_bar.set(0)
        self._set_status("Starting download...", "white")

        # Record in database
        try:
            record_id = self.database.insert_download(
                url=url, title="Fetching...", format=format_name
            )
        except Exception:  # noqa: BLE001  # any DB failure must reset the UI
            with self._download_lock:
                self._is_downloading = False
            self.download_btn.configure(state="normal", text="Download")
            self._set_status("Database error — could not start download", "red")
            return

        thread = threading.Thread(
            target=self._download_worker,
            args=(url, format_preset, record_id),
            daemon=True,
        )
        thread.start()

    def _download_worker(
        self,
        url: str,
        format_preset: dict[str, Any],
        record_id: int,
    ) -> None:
        """Background download worker. Runs in separate thread."""
        try:
            success = self.downloader.download(
                url=url,
                output_dir=self.output_folder,
                format_preset=format_preset,
                progress_callback=self._progress_callback,
            )

            if success:
                try:
                    self.database.update_status(
                        download_id=record_id,
                        status="completed",
                        file_path=str(self.output_folder),
                    )
                except Exception:  # noqa: BLE001, S110  # DB update failure is non-fatal
                    pass  # DB update failure is non-fatal
                self.after(0, self._on_download_complete, True, "")
            else:
                try:
                    self.database.update_status(
                        download_id=record_id,
                        status="failed",
                        error_message="Download failed",
                    )
                except Exception:  # noqa: BLE001, S110  # DB update failure is non-fatal
                    pass  # DB update failure is non-fatal
                self.after(0, self._on_download_complete, False, "Download failed")

        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception as exc:  # noqa: BLE001  # crash protection: UI must always reset
            # Crash protection: ensure UI is always reset
            try:
                self.database.update_status(
                    download_id=record_id,
                    status="failed",
                    error_message=f"Thread crash: {type(exc).__name__}",
                )
            except Exception:  # noqa: BLE001, S110  # status update is best effort
                pass
            self.after(
                0,
                self._on_download_complete,
                False,
                f"Unexpected error: {type(exc).__name__}",
            )

    def _progress_callback(self, status: dict[str, Any]) -> None:
        """Thread-safe progress callback from download worker."""
        self.after(0, self._update_progress, status)

    def _update_progress(self, status: dict[str, Any]) -> None:
        """Update UI with progress info. Must run on main thread."""
        dl_status = status.get("status", "")

        if dl_status == "downloading":
            total = status.get("total_bytes") or status.get("total_bytes_estimate", 0)
            downloaded = status.get("downloaded_bytes", 0)
            if total and total > 0:
                progress = downloaded / total
                self.progress_bar.set(progress)
                pct = int(progress * 100)
                self._set_status(f"Downloading... {pct}%", "white")
            else:
                self._set_status("Downloading...", "white")

        elif dl_status == "finished":
            self.progress_bar.set(1.0)
            self._set_status("Processing...", "white")

        elif dl_status == "error":
            msg = status.get("message", "Unknown error")
            self._set_status(f"Error: {msg}", "red")

    def _on_download_complete(self, success: bool, error_msg: str) -> None:
        """Reset UI after download completes. Must run on main thread."""
        with self._download_lock:
            self._is_downloading = False
        self.download_btn.configure(state="normal", text="Download")

        if success:
            self.progress_bar.set(1.0)
            self._set_status("Download complete!", "green")
        else:
            self.progress_bar.set(0)
            self._set_status(f"Failed: {error_msg}", "red")

        self._refresh_history()

    def _set_status(self, text: str, color: str = "gray") -> None:
        """Update status label text and color."""
        self.status_label.configure(text=text, text_color=color)

    def _refresh_history(self) -> None:
        """Refresh history display from database."""
        # Clear existing entries
        for widget in self.history_frame.winfo_children():
            widget.destroy()

        records = self.database.get_history(limit=50)

        if not records:
            ctk.CTkLabel(
                self.history_frame,
                text="No downloads yet",
                text_color="gray",
            ).grid(row=0, column=0, padx=10, pady=10)
            return

        for i, record in enumerate(records):
            status_color = {
                "completed": "green",
                "failed": "red",
                "pending": "orange",
                "downloading": "yellow",
            }.get(record.status, "gray")

            row_frame = ctk.CTkFrame(self.history_frame)
            row_frame.grid(row=i, column=0, padx=5, pady=2, sticky="ew")
            row_frame.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row_frame,
                text=f"[{record.status.upper()}]",
                text_color=status_color,
                width=100,
            ).grid(row=0, column=0, padx=(10, 5), pady=5)

            title_text = record.title if record.title else record.url
            ctk.CTkLabel(
                row_frame,
                text=title_text,
                anchor="w",
            ).grid(row=0, column=1, padx=5, pady=5, sticky="ew")

            ctk.CTkLabel(
                row_frame,
                text=record.format,
                width=80,
            ).grid(row=0, column=2, padx=(5, 10), pady=5)
