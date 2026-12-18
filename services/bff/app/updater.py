"""GlobalValue v3.0 Mandatory Update Engine from GitHub Releases (Bloque 5).

Checks https://api.github.com/repos/ryker-ai/globalvalue/releases/latest,
compares semantic versions, enforces configurable grace period (default 3 days),
selects the right installer asset per OS, and verifies SHA256SUMS.txt before execution.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys
from typing import Any, Optional

import httpx

from services.bff.app.version import APP_VERSION

GITHUB_LATEST_RELEASE_URL = "https://api.github.com/repos/ryker-ai/globalvalue/releases/latest"


def parse_semver(tag: str) -> tuple[int, int, int]:
    clean = tag.strip().lstrip("vV").split("-")[0].split("+")[0]
    parts = clean.split(".")
    nums = [int(p) if p.isdigit() else 0 for p in parts[:3]]
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def is_newer_version(current: str, latest: str) -> bool:
    return parse_semver(latest) > parse_semver(current)


def select_asset_for_platform(assets: list[dict[str, Any]], platform: str | None = None) -> Optional[dict[str, Any]]:
    plat = (platform or sys.platform).lower()
    suffixes = {
        "win32": (".exe", ".msi"),
        "windows": (".exe", ".msi"),
        "darwin": (".dmg",),
        "macos": (".dmg",),
        "linux": (".deb", ".appimage"),
        "android": (".apk",),
        "ios": (".ipa",),
    }.get(plat, (".deb",))
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if any(name.endswith(s) for s in suffixes):
            return asset
    return None


def verify_file_sha256(file_path: Path, expected_sha256: str) -> bool:
    """Mandatory integrity check before launching any downloaded installer (Bloque 5.4)."""
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower() == expected_sha256.strip().lower()


def check_for_mandatory_update(
    *,
    current_version: str = APP_VERSION,
    platform: str | None = None,
    grace_days: int = 3,
    simulate_latest: Optional[str] = None,
) -> dict[str, Any]:
    """Check GitHub Releases latest tag and return update decision + asset + checksum info."""
    plat = (platform or sys.platform).lower()
    if simulate_latest:
        newer = is_newer_version(current_version, simulate_latest)
        return {
            "status": "update_required" if newer else "up_to_date",
            "mandatory": newer,
            "grace_days": grace_days,
            "current_version": current_version,
            "latest_version": simulate_latest.lstrip("v"),
            "platform": plat,
            "release_notes": f"Actualización simulada a {simulate_latest} con mejoras de seguridad y rendimiento.",
            "download_url": f"https://github.com/ryker-ai/globalvalue/releases/tag/v{simulate_latest.lstrip('v')}",
            "checksums_url": f"https://github.com/ryker-ai/globalvalue/releases/download/v{simulate_latest.lstrip('v')}/SHA256SUMS.txt",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    try:
        resp = httpx.get(
            GITHUB_LATEST_RELEASE_URL,
            headers={"Accept": "application/vnd.github+json", "User-Agent": f"GlobalValue/{current_version}"},
            timeout=5.0,
        )
        resp.raise_for_status()
        data = resp.json()
        latest_tag = str(data.get("tag_name") or current_version)
        newer = is_newer_version(current_version, latest_tag)
        assets = data.get("assets") or []
        picked = select_asset_for_platform(assets, plat)
        checksums_asset = next((a for a in assets if str(a.get("name", "")).upper() == "SHA256SUMS.TXT"), None)

        return {
            "status": "update_required" if newer else "up_to_date",
            "mandatory": newer,
            "grace_days": grace_days,
            "current_version": current_version,
            "latest_version": latest_tag.lstrip("v"),
            "platform": plat,
            "release_notes": (data.get("body") or "")[:600],
            "asset_name": picked.get("name") if picked else None,
            "asset_size_bytes": picked.get("size") if picked else None,
            "download_url": picked.get("browser_download_url") if picked else data.get("html_url"),
            "checksums_url": checksums_asset.get("browser_download_url") if checksums_asset else None,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception:
        return {
            "status": "offline",
            "mandatory": False,
            "grace_days": grace_days,
            "current_version": current_version,
            "latest_version": None,
            "platform": plat,
            "message": "Sin conexión con GitHub Releases; se permite arranque en modo offline y reintento automático.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
