"""Automatic temporary file TTL cleanup utilities."""
from __future__ import annotations

import time
from pathlib import Path


def cleanup_expired_files(directories: list[Path], ttl_minutes: int) -> int:
    """Remove files older than ttl_minutes from the given directories. Returns count deleted."""
    now = time.time()
    cutoff = now - (ttl_minutes * 60)
    deleted = 0
    for directory in directories:
        if not directory.exists():
            continue
        for entry in directory.iterdir():
            if not entry.is_file():
                continue
            try:
                if entry.stat().st_mtime < cutoff:
                    entry.unlink(missing_ok=True)
                    deleted += 1
            except OSError:
                continue
    return deleted


def wipe_directory_files(directories: list[Path]) -> int:
    """Delete all files inside directories immediately (for user Delete All Data)."""
    deleted = 0
    for directory in directories:
        if not directory.exists():
            continue
        for entry in directory.iterdir():
            if entry.is_file():
                try:
                    entry.unlink(missing_ok=True)
                    deleted += 1
                except OSError:
                    continue
    return deleted
