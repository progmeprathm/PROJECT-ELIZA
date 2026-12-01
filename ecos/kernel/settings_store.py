"""On-device settings and safety permission persistence."""

from __future__ import annotations

import json
from typing import Any, Dict
from ..paths import get_settings_file

DEFAULT_SETTINGS: Dict[str, Any] = {
    "onboarded": False,
    "experience_level": "simple",  # simple | advanced | developer
    "allow_file_read": True,
    "allow_file_write": False,
    "allow_shell": False,
    "require_approval_for_destructive": True,
    "allowed_folders": [],
    "preferred_model": "auto",
}


def load_settings() -> Dict[str, Any]:
    path = get_settings_file()
    data = dict(DEFAULT_SETTINGS)
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data.update(raw)
        except Exception:
            pass
    return data


def save_settings(updates: Dict[str, Any]) -> Dict[str, Any]:
    current = load_settings()
    for key, val in updates.items():
        if key in DEFAULT_SETTINGS:
            current[key] = val
    path = get_settings_file()
    path.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current
