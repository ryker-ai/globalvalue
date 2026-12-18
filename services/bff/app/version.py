"""Single source of truth for GlobalValue version and OS-specific user data paths."""

from __future__ import annotations

import os
from pathlib import Path
import sys


def get_app_version() -> str:
    candidates = [
        Path(getattr(sys, "_MEIPASS", "")) / "VERSION",
        Path(__file__).resolve().parents[3] / "VERSION",
    ]
    for path in candidates:
        if path.is_file():
            text = path.read_text(encoding="utf-8").strip()
            if text:
                return text
    return "2.1.1"


def get_user_data_dir() -> Path:
    """Return persistent per-OS user data directory (never /tmp on desktop)."""
    if sys.platform == "win32":
        base = Path(os.getenv("APPDATA", Path.home())) / "GlobalValue"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "GlobalValue"
    else:
        base = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "globalvalue"
    base.mkdir(parents=True, exist_ok=True)
    return base


APP_VERSION = get_app_version()
