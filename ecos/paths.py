"""Cross-platform application data paths for E.L.I.Z.A.

Stores mutable runtime state (SQLite database, logs, API keys, settings)
in %LOCALAPPDATA%\ELIZA on Windows (or XDG/Application Support on other OSes),
keeping the installation/repo directory clean and read-only safe.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "ELIZA"


def get_data_dir() -> Path:
    """Return the root mutable data directory for E.L.I.Z.A., creating it if needed."""
    override = os.environ.get("ELIZA_DATA_DIR")
    if override:
        base = Path(override).expanduser().resolve()
    elif sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            base = Path(local_app_data) / APP_NAME
        else:
            base = Path.home() / "AppData" / "Local" / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME")
        base = (Path(xdg_data) if xdg_data else Path.home() / ".local" / "share") / APP_NAME

    base.mkdir(parents=True, exist_ok=True)
    return base


def get_db_path() -> Path:
    """Return the SQLite database file path."""
    return get_data_dir() / "ecos.db"


def get_logs_dir() -> Path:
    """Return the directory for runtime & crash logs."""
    logs_dir = get_data_dir() / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    return logs_dir


def get_keys_file() -> Path:
    """Return the path for persisted provider API keys."""
    return get_data_dir() / "keys.json"


def get_settings_file() -> Path:
    """Return the path for persisted on-device settings & permissions."""
    return get_data_dir() / "settings.json"
