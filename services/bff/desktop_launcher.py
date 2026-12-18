"""Standalone Desktop Launcher for GlobalValue (Windows / macOS / Linux).

Starts the integrated FastAPI BFF on 127.0.0.1:18080 (or next free port),
mounts the compiled PWA bundle when available, and emits structured JSON logs
to the user's local application log directory.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import socket
import sys
import threading
import time
import webbrowser

from fastapi.staticfiles import StaticFiles
import uvicorn

from services.bff.app.main import APP_VERSION, app


def _log_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.getenv("LOCALAPPDATA", Path.home())) / "GlobalValue" / "logs"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Logs" / "GlobalValue"
    else:
        base = Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "globalvalue"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _configure_launcher_logger() -> logging.Logger:
    log = logging.getLogger("globalvalue.desktop_launcher")
    if not log.handlers:
        log.setLevel(logging.INFO)
        fmt = logging.Formatter("%(message)s")
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        log.addHandler(sh)
        try:
            fh = logging.FileHandler(_log_dir() / "launcher.log", encoding="utf-8")
            fh.setFormatter(fmt)
            log.addHandler(fh)
        except Exception:
            pass
    return log


def _emit_json(log: logging.Logger, event: str, **fields: object) -> None:
    log.info(
        json.dumps(
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "component": "desktop_launcher",
                "version": APP_VERSION,
                "event": event,
                **fields,
            }
        )
    )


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
    log = _configure_launcher_logger()
    preferred_port = int(os.getenv("GLOBALVALUE_PORT", "18080"))
    port = _find_free_port(preferred_port)
    pwa_dir = _locate_pwa_dir()
    if pwa_dir is not None:
        app.mount("/", StaticFiles(directory=str(pwa_dir), html=True), name="pwa")

    open_browser = os.getenv("GLOBALVALUE_OPEN_BROWSER", "1") == "1"
    _emit_json(
        log,
        "startup",
        host="127.0.0.1",
        port=port,
        pwa_mounted=pwa_dir is not None,
        open_browser=open_browser,
        platform=sys.platform,
    )

    if open_browser:
        def _open() -> None:
            time.sleep(1.2)
            webbrowser.open(f"http://127.0.0.1:{port}")

        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
