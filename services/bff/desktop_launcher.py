"""Standalone Desktop Launcher for GlobalValue (Windows / macOS / Linux).

- Uses persistent OS-specific user data directory for SQLite DB (APPDATA / Application Support / XDG_DATA_HOME)
- Assigns a free loopback port dynamically if 127.0.0.1:18080 is busy
- Waits for /health HTTP 200 before opening the browser window
- Handles SIGTERM/SIGINT cleanly and emits structured JSON logs to launcher.log
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import signal
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

from fastapi.staticfiles import StaticFiles
import uvicorn

from services.bff.app.version import APP_VERSION, get_user_data_dir

# Ensure persistent user SQLite database path before importing BFF app
os.environ.setdefault("GLOBALVALUE_DB_PATH", str(get_user_data_dir() / "globalvalue.db"))

from services.bff.app.main import app  # noqa: E402


def _log_dir() -> Path:
    d = get_user_data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ensure_stdio() -> None:
    """Prevent crashes under PyInstaller --windowed on Windows where stdout/stderr are None."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _configure_launcher_logger() -> logging.Logger:
    _ensure_stdio()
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


def _wait_until_healthy(port: int, timeout_seconds: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    url = f"http://127.0.0.1:{port}/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> None:
    log = _configure_launcher_logger()
    preferred_port = int(os.getenv("GLOBALVALUE_PORT", "18080"))
    port = _find_free_port(preferred_port)
    pwa_dir = _locate_pwa_dir()
    if pwa_dir is not None:
        app.mount("/", StaticFiles(directory=str(pwa_dir), html=True), name="pwa")

    open_browser = os.getenv("GLOBALVALUE_OPEN_BROWSER", "1") == "1"
    if os.getenv("GLOBALVALUE_SKIP_UPDATE_CHECK", "0") != "1":
        try:
            from services.bff.app.updater import check_for_mandatory_update

            upd = check_for_mandatory_update(current_version=APP_VERSION)
            _emit_json(log, "mandatory_update_check", status=upd.get("status"), latest=upd.get("latest_version"), mandatory=upd.get("mandatory"))
        except Exception:
            pass
    _emit_json(
        log,
        "startup",
        host="127.0.0.1",
        port=port,
        db_path=os.environ.get("GLOBALVALUE_DB_PATH"),
        pwa_mounted=pwa_dir is not None,
        open_browser=open_browser,
        platform=sys.platform,
    )

    if open_browser:
        def _open_when_ready() -> None:
            if _wait_until_healthy(port, timeout_seconds=12.0):
                _emit_json(log, "health_ready_opening_browser", url=f"http://127.0.0.1:{port}")
                webbrowser.open(f"http://127.0.0.1:{port}")
            else:
                _emit_json(log, "health_timeout", port=port)

        threading.Thread(target=_open_when_ready, daemon=True).start()

    def _handle_shutdown(signum: int, _frame: object) -> None:
        _emit_json(log, "shutdown_signal", signum=signum)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", log_config=None)


if __name__ == "__main__":
    main()
