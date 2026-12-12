"""
Core yt-dlp wrapper module.
ZERO imports from UI frameworks.
"""

import ipaddress
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yt_dlp

from src.config import YDL_BASE_OPTS

# Metacharacters that must never appear in URLs passed to yt-dlp
_FORBIDDEN_URL_CHARS = frozenset(";|&$`\n\r\t")

# Private/loopback network prefixes to block
_BLOCKED_HOSTNAMES = frozenset({"localhost", "localhost.", ""})


def _is_private_ip(hostname: str) -> bool:
    """Check if a hostname resolves to a private/loopback IP address."""
    try:
        addr = ipaddress.ip_address(hostname)
        return addr.is_private or addr.is_loopback or addr.is_reserved
    except ValueError:
        return False


def validate_url(url: str) -> bool:
    """
    Validate URL format and security.
    Raises ValueError if invalid.

    Checks:
    1. Structural validation via urllib.parse
    2. Only http/https schemes allowed
    3. Shell metacharacter rejection
    4. Localhost/private IP blocking
    """
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("URL is empty")

    # Structural parse
    parsed = urlparse(cleaned)

    # Scheme check
    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"Invalid URL scheme: {parsed.scheme!r} (only http/https allowed)"
        )

    # Hostname check
    hostname = parsed.hostname or ""
    if not hostname:
        raise ValueError("URL has no hostname")

    # Block localhost and private IPs
    if hostname in _BLOCKED_HOSTNAMES or _is_private_ip(hostname):
        raise ValueError(
            f"URLs targeting private/loopback addresses are blocked: {hostname}"
        )

    # Defense-in-depth: regex check for basic domain structure
    pattern = re.compile(r"^https?://[\w\-\.]+\.\w+")
    if not pattern.match(cleaned):
        raise ValueError(f"Invalid URL format: {url}")

    # Shell metacharacter check (both raw and URL-encoded)
    if _FORBIDDEN_URL_CHARS & set(cleaned):
        raise ValueError("URL contains forbidden characters")

    # Check for URL-encoded forbidden characters
    encoded_forbidden = ["%3b", "%7c", "%26", "%24", "%60", "%0a", "%0d"]
    lower_url = cleaned.lower()
    for enc in encoded_forbidden:
        if enc in lower_url:
            raise ValueError("URL contains URL-encoded forbidden characters")

    return True


def secure_output_path(base_dir: Path, filename: str) -> Path:
    """
    Safely resolve an output path within base_dir.
    Prevents directory traversal on both POSIX and Windows.
    Raises ValueError if traversal is detected.
    """
    normalized = filename.replace("\\", "/")
    if ".." in normalized.split("/"):
        raise ValueError("Path traversal detected in filename")
    resolved_base = base_dir.resolve()
    resolved_output = (base_dir / filename).resolve()
    if not str(resolved_output).startswith(str(resolved_base)):
        raise ValueError("Path traversal attempt: output path escapes base directory")
    return resolved_output


class YtDlpWrapper:
    """Secure wrapper around yt-dlp with input validation."""

    def __init__(self) -> None:
        self.base_opts: dict[str, Any] = YDL_BASE_OPTS.copy()

    def _validate_url(self, url: str) -> bool:
        """
        Validate URL format and security.
        Raises ValueError if invalid.
        """
        return validate_url(url)

    def _build_ydl_opts(
        self,
        output_dir: Path,
        format_preset: dict[str, Any],
        progress_callback: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Merge base options with format preset and callbacks."""
        resolved_dir = output_dir.resolve()
        resolved_dir.mkdir(parents=True, exist_ok=True)

        opts: dict[str, Any] = {**self.base_opts}

        # Apply format
        opts["format"] = format_preset.get("format", "bestvideo+bestaudio/best")

        # Apply merge format if specified
        merge_fmt = format_preset.get("merge_format")
        if merge_fmt is not None:
            opts["merge_output_format"] = merge_fmt

        # Apply postprocessors
        postprocessors = format_preset.get("postprocessors", [])
        if postprocessors:
            opts["postprocessors"] = postprocessors

        # Output template
        opts["outtmpl"] = str(resolved_dir / "%(title)s.%(ext)s")

        # Progress hooks
        if progress_callback is not None:
            opts["progress_hooks"] = [progress_callback]

        return opts

    def download(
        self,
        url: str,
        output_dir: Path,
        format_preset: dict[str, Any],
        progress_callback: Callable[[dict[str, Any]], None] | None = None,
    ) -> bool:
        """
        Execute download with yt-dlp.
        Returns True on success, False on failure.
        Never raises — all errors reported via progress_callback.
        """
        try:
            self._validate_url(url)
            ydl_opts = self._build_ydl_opts(
                output_dir, format_preset, progress_callback
            )

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[no-untyped-call]
                ydl.download([url])

            if progress_callback is not None:
                progress_callback({"status": "finished"})

            return True

        except yt_dlp.utils.DownloadError as e:
            if progress_callback is not None:
                progress_callback({"status": "error", "message": str(e)})
            return False

        except ValueError as e:
            if progress_callback is not None:
                progress_callback({"status": "error", "message": str(e)})
            return False

        except (FileNotFoundError, PermissionError, OSError) as e:
            if progress_callback is not None:
                progress_callback(
                    {"status": "error", "message": f"File system error: {e}"}
                )
            return False

        except (KeyboardInterrupt, SystemExit):
            # Never swallow these — let them propagate
            raise

        except Exception as e:  # noqa: BLE001  # defensive catch, reported via progress callback
            # Defensive catch for truly unexpected errors only.
            # Logged here instead of crashing the download thread.
            if progress_callback is not None:
                progress_callback(
                    {
                        "status": "error",
                        "message": f"Unexpected error: {type(e).__name__}",
                    }
                )
            return False
