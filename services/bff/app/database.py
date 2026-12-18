"""SQLite persistence layer for GlobalValue BFF (portfolio, watchlist, scenarios, alerts)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from typing import Any


class BffDatabase:
    """Lightweight SQLite store for user portfolio, watchlist, saved scenarios, and alerts."""

    def __init__(self, db_path: str | None = None) -> None:
        default_path = os.getenv("GLOBALVALUE_DB_PATH", "/tmp/globalvalue_bff.db")
        self.db_path = db_path or default_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS portfolio_positions (
                    ticker TEXT PRIMARY KEY,
                    shares REAL NOT NULL,
                    avg_cost REAL NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'USD',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS watchlist (
                    ticker TEXT PRIMARY KEY,
                    added_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS portfolio_scenarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    weights_json TEXT NOT NULL,
                    metrics_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            # Seed starter positions if empty so first-time UX has real portfolio data
            cur = conn.execute("SELECT COUNT(*) AS c FROM portfolio_positions")
            if cur.fetchone()["c"] == 0:
                now = datetime.now(timezone.utc).isoformat()
                starter = [
                    ("V", 110.0, 278.50, "USD", now),
                    ("MSFT", 70.0, 398.00, "USD", now),
                    ("ITX.MC", 380.0, 44.20, "EUR", now),
                    ("JNJ", 95.0, 152.00, "USD", now),
                ]
                conn.executemany(
                    "INSERT INTO portfolio_positions (ticker, shares, avg_cost, currency, updated_at) VALUES (?, ?, ?, ?, ?)",
                    starter,
                )
                conn.executemany(
                    "INSERT OR IGNORE INTO watchlist (ticker, added_at) VALUES (?, ?)",
                    [("PG", now), ("V", now), ("ITX.MC", now)],
                )

    def list_positions(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM portfolio_positions ORDER BY ticker").fetchall()
            return [dict(r) for r in rows]

    def upsert_position(self, ticker: str, shares: float, avg_cost: float, currency: str = "USD") -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        tk = ticker.upper().strip()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO portfolio_positions (ticker, shares, avg_cost, currency, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(ticker) DO UPDATE SET
                    shares = excluded.shares,
                    avg_cost = excluded.avg_cost,
                    currency = excluded.currency,
                    updated_at = excluded.updated_at
                """,
                (tk, shares, avg_cost, currency.upper(), now),
            )
        return {"ticker": tk, "shares": shares, "avg_cost": avg_cost, "currency": currency.upper(), "updated_at": now}

    def delete_position(self, ticker: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM portfolio_positions WHERE ticker = ?", (ticker.upper(),))
            return cur.rowcount > 0

    def list_watchlist(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM watchlist ORDER BY added_at DESC").fetchall()
            return [dict(r) for r in rows]

    def add_watchlist(self, ticker: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        tk = ticker.upper().strip()
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO watchlist (ticker, added_at) VALUES (?, ?)",
                (tk, now),
            )
        return {"ticker": tk, "added_at": now}

    def remove_watchlist(self, ticker: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker.upper(),))
            return cur.rowcount > 0

    def save_scenario(
        self,
        name: str,
        strategy: str,
        weights: dict[str, float],
        metrics: dict[str, float],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO portfolio_scenarios (name, strategy, weights_json, metrics_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, strategy, json.dumps(weights), json.dumps(metrics), now),
            )
            scenario_id = cur.lastrowid
        return {
            "id": scenario_id,
            "name": name,
            "strategy": strategy,
            "weights": weights,
            "metrics": metrics,
            "created_at": now,
        }

    def list_scenarios(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM portfolio_scenarios ORDER BY id DESC LIMIT 25").fetchall()
            return [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "strategy": r["strategy"],
                    "weights": json.loads(r["weights_json"]),
                    "metrics": json.loads(r["metrics_json"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    def log_alert(self, ticker: str, alert_type: str, reason: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO alerts (ticker, alert_type, reason, created_at) VALUES (?, ?, ?, ?)",
                (ticker.upper(), alert_type, reason, now),
            )
            alert_id = cur.lastrowid
        return {"id": alert_id, "ticker": ticker.upper(), "alert_type": alert_type, "reason": reason, "created_at": now}

    def list_alerts(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def export_backup_payload(self) -> dict[str, Any]:
        """Export user state ready for Google Drive drive.appdata AES-256 encryption."""
        payload = {
            "version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "portfolio_positions": self.list_positions(),
            "watchlist": self.list_watchlist(),
            "portfolio_scenarios": self.list_scenarios(),
        }
        canonical = json.dumps(payload, sort_keys=True)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return {"payload": payload, "sha256": digest, "size_bytes": len(canonical.encode("utf-8"))}
