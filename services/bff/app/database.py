"""SQLite persistence layer for GlobalValue BFF (Phase 2 + Phase 3 full data & GDPR support)."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
from typing import Any


class BffDatabase:
    """SQLite store for portfolio, watchlist, saved views, automations, notes, webhooks, activity & GDPR."""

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
                CREATE TABLE IF NOT EXISTS saved_views (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    preset TEXT NOT NULL,
                    min_score REAL NOT NULL DEFAULT 0,
                    min_dividend_years INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS automation_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    trigger_metric TEXT NOT NULL,
                    operator TEXT NOT NULL,
                    threshold REAL NOT NULL,
                    action_type TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    author TEXT NOT NULL DEFAULT 'usuario',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS webhooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    events_json TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS activity_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS gdpr_consent (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    accepted INTEGER NOT NULL DEFAULT 1,
                    policy_version TEXT NOT NULL DEFAULT '2.0.1',
                    updated_at TEXT NOT NULL
                );
                """
            )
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
                conn.execute(
                    "INSERT OR IGNORE INTO saved_views (name, preset, min_score, min_dividend_years, created_at) VALUES (?, ?, ?, ?, ?)",
                    ("Calidad + Dividendos 10a+", "dividend_growers", 75.0, 10, now),
                )
                conn.execute(
                    "INSERT INTO automation_rules (name, trigger_metric, operator, threshold, action_type, enabled, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                    ("Avisar si riesgo geopolítico entra en crisis", "horizon_risk", ">=", 60.0, "NOTIFICAR", now),
                )
                conn.execute(
                    "INSERT INTO activity_log (action, detail, created_at) VALUES (?, ?, ?)",
                    ("INICIO_SESION", "Cartera inicializada en modo local-first", now),
                )

    def log_activity(self, action: str, detail: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO activity_log (action, detail, created_at) VALUES (?, ?, ?)",
                (action, detail, now),
            )

    def list_activity(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def list_positions(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM portfolio_positions ORDER BY ticker").fetchall()
            return [dict(r) for r in rows]

    def upsert_position(self, ticker: str, shares: float, avg_cost: float, currency: str = "USD") -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        tk = ticker.upper().strip()
        with self._connect() as conn:
            existing = conn.execute("SELECT ticker FROM portfolio_positions WHERE ticker = ?", (tk,)).fetchone()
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
        was_update = existing is not None
        self.log_activity("POSICION_ACTUALIZADA" if was_update else "POSICION_CREADA", f"{tk}: {shares} acc @ {avg_cost} {currency.upper()}")
        return {
            "ticker": tk,
            "shares": shares,
            "avg_cost": avg_cost,
            "currency": currency.upper(),
            "updated_at": now,
            "duplicate_updated": was_update,
        }

    def delete_position(self, ticker: str) -> bool:
        tk = ticker.upper().strip()
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM portfolio_positions WHERE ticker = ?", (tk,))
            deleted = cur.rowcount > 0
        if deleted:
            self.log_activity("POSICION_ELIMINADA", tk)
        return deleted

    def export_portfolio_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["ticker", "shares", "avg_cost", "currency", "updated_at"])
        writer.writeheader()
        for row in self.list_positions():
            writer.writerow(row)
        return buf.getvalue()

    def import_portfolio_csv(self, csv_text: str) -> dict[str, Any]:
        reader = csv.DictReader(io.StringIO(csv_text.strip()))
        imported = 0
        duplicates_updated = 0
        errors: list[str] = []
        for idx, row in enumerate(reader, start=2):
            try:
                tk = (row.get("ticker") or "").strip().upper()
                shares = float(row.get("shares") or 0)
                avg_cost = float(row.get("avg_cost") or 0)
                currency = (row.get("currency") or "USD").strip().upper()
                if not tk or shares <= 0 or avg_cost <= 0:
                    errors.append(f"Fila {idx}: datos incompletos o no válidos.")
                    continue
                res = self.upsert_position(tk, shares, avg_cost, currency)
                imported += 1
                if res["duplicate_updated"]:
                    duplicates_updated += 1
            except Exception as exc:
                errors.append(f"Fila {idx}: {exc}")
        return {"imported": imported, "duplicates_updated": duplicates_updated, "errors": errors}

    def list_watchlist(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM watchlist ORDER BY added_at DESC").fetchall()
            return [dict(r) for r in rows]

    def add_watchlist(self, ticker: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        tk = ticker.upper().strip()
        with self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO watchlist (ticker, added_at) VALUES (?, ?)", (tk, now))
        self.log_activity("FAVORITO_ANADIDO", tk)
        return {"ticker": tk, "added_at": now}

    def remove_watchlist(self, ticker: str) -> bool:
        tk = ticker.upper().strip()
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM watchlist WHERE ticker = ?", (tk,))
            return cur.rowcount > 0

    def save_scenario(self, name: str, strategy: str, weights: dict[str, float], metrics: dict[str, float]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO portfolio_scenarios (name, strategy, weights_json, metrics_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, strategy, json.dumps(weights), json.dumps(metrics), now),
            )
            scenario_id = cur.lastrowid
        self.log_activity("ESCENARIO_GUARDADO", f"{name} ({strategy})")
        return {"id": scenario_id, "name": name, "strategy": strategy, "weights": weights, "metrics": metrics, "created_at": now}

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

    def list_saved_views(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM saved_views ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def upsert_saved_view(self, name: str, preset: str, min_score: float, min_dividend_years: int) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO saved_views (name, preset, min_score, min_dividend_years, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    preset = excluded.preset,
                    min_score = excluded.min_score,
                    min_dividend_years = excluded.min_dividend_years
                """,
                (name.strip(), preset, min_score, min_dividend_years, now),
            )
        self.log_activity("VISTA_GUARDADA", name.strip())
        return {"name": name.strip(), "preset": preset, "min_score": min_score, "min_dividend_years": min_dividend_years, "created_at": now}

    def delete_saved_view(self, view_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM saved_views WHERE id = ?", (view_id,))
            return cur.rowcount > 0

    def list_automations(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM automation_rules ORDER BY id DESC").fetchall()
            return [{**dict(r), "enabled": bool(r["enabled"])} for r in rows]

    def create_automation(self, name: str, trigger_metric: str, operator: str, threshold: float, action_type: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO automation_rules (name, trigger_metric, operator, threshold, action_type, enabled, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (name.strip(), trigger_metric, operator, threshold, action_type, now),
            )
            rule_id = cur.lastrowid
        self.log_activity("AUTOMATIZACION_CREADA", name.strip())
        return {"id": rule_id, "name": name.strip(), "trigger_metric": trigger_metric, "operator": operator, "threshold": threshold, "action_type": action_type, "enabled": True, "created_at": now}

    def delete_automation(self, rule_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM automation_rules WHERE id = ?", (rule_id,))
            return cur.rowcount > 0

    def list_notes(self, entity_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if entity_id:
                rows = conn.execute("SELECT * FROM notes WHERE entity_id = ? ORDER BY id DESC", (entity_id.upper(),)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM notes ORDER BY id DESC LIMIT 50").fetchall()
            return [dict(r) for r in rows]

    def add_note(self, entity_id: str, content: str, author: str = "usuario") -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO notes (entity_id, content, author, created_at) VALUES (?, ?, ?, ?)",
                (entity_id.upper().strip(), content.strip(), author, now),
            )
            note_id = cur.lastrowid
        self.log_activity("NOTA_ANADIDA", f"{entity_id.upper().strip()}")
        return {"id": note_id, "entity_id": entity_id.upper().strip(), "content": content.strip(), "author": author, "created_at": now}

    def list_webhooks(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM webhooks ORDER BY id DESC").fetchall()
            return [{"id": r["id"], "url": r["url"], "events": json.loads(r["events_json"]), "enabled": bool(r["enabled"]), "created_at": r["created_at"]} for r in rows]

    def create_webhook(self, url: str, events: list[str]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT OR REPLACE INTO webhooks (url, events_json, enabled, created_at) VALUES (?, ?, 1, ?)",
                (url.strip(), json.dumps(events), now),
            )
            wh_id = cur.lastrowid
        self.log_activity("WEBHOOK_CONFIGURADO", url.strip())
        return {"id": wh_id, "url": url.strip(), "events": events, "enabled": True, "created_at": now}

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
        """GDPR & Google Drive drive.appdata full user data export."""
        payload = {
            "version": 2,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "portfolio_positions": self.list_positions(),
            "watchlist": self.list_watchlist(),
            "portfolio_scenarios": self.list_scenarios(),
            "saved_views": self.list_saved_views(),
            "automation_rules": self.list_automations(),
            "notes": self.list_notes(),
            "activity_log": self.list_activity(limit=100),
        }
        canonical = json.dumps(payload, sort_keys=True)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return {"payload": payload, "sha256": digest, "size_bytes": len(canonical.encode("utf-8"))}

    def erase_all_user_data(self) -> dict[str, Any]:
        """GDPR Art. 17 right to erasure: permanently wipes all personal user tables."""
        tables = [
            "portfolio_positions",
            "watchlist",
            "portfolio_scenarios",
            "alerts",
            "saved_views",
            "automation_rules",
            "notes",
            "webhooks",
            "activity_log",
        ]
        with self._connect() as conn:
            for t in tables:
                conn.execute(f"DELETE FROM {t}")
        return {"erased": True, "tables_cleared": tables, "erased_at": datetime.now(timezone.utc).isoformat()}

    def get_gdpr_consent(self) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM gdpr_consent WHERE id = 1").fetchone()
            if row is None:
                now = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    "INSERT INTO gdpr_consent (id, accepted, policy_version, updated_at) VALUES (1, 1, '2.0.1', ?)",
                    (now,),
                )
                return {"accepted": True, "policy_version": "2.0.1", "updated_at": now}
            return {"accepted": bool(row["accepted"]), "policy_version": row["policy_version"], "updated_at": row["updated_at"]}

    def set_gdpr_consent(self, accepted: bool, policy_version: str = "2.0.1") -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO gdpr_consent (id, accepted, policy_version, updated_at)
                VALUES (1, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET accepted = excluded.accepted, policy_version = excluded.policy_version, updated_at = excluded.updated_at
                """,
                (1 if accepted else 0, policy_version, now),
            )
        self.log_activity("RGPD_CONSENTIMIENTO", f"accepted={accepted} v{policy_version}")
        return {"accepted": accepted, "policy_version": policy_version, "updated_at": now}
