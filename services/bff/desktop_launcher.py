"""Standalone Desktop Launcher for GlobalValue (Windows / macOS / Linux).

Starts the integrated FastAPI BFF + serves the compiled PWA bundle on a local
loopback port (127.0.0.1) so desktop executables run with zero technical setup.
"""

from __future__ import annotations

import os
from pathlib import Path
import socket
import sys
import threading
import time
import webbrowser

from fastapi.staticfiles import StaticFiles
import uvicorn

from services.bff.app.main import app


def _find_free_port(preferred: int = 18080) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _locate_pwa_dir() -> Path | None:
    candidates = [
        Path(getattr(sys, "_MEIPASS", "")) / "web",
        Path(__file__).resolve().parents[2] / "apps" / "mobile" / "build" / "web",
    ]
    for path in candidates:
        if path.is_dir() and (path / "index.html").is_file():
            return path
    return None


def main() -> None:
    port = int(os.getenv("GLOBALVALUE_PORT", str(_find_free_port(18080))))
    pwa_dir = _locate_pwa_dir()
    if pwa_dir is not None:
        app.mount("/", StaticFiles(directory=str(pwa_dir), html=True), name="pwa")

    if os.getenv("GLOBALVALUE_OPEN_BROWSER", "1") == "1":
        def _open() -> None:
            time.sleep(1.2)
            webbrowser.open(f"http://127.0.0.1:{port}")

        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
