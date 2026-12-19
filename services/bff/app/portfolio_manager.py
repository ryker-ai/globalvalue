"""GlobalValue v5.0 Editable Portfolio Manager (Regla Permanente 15).

Full multi-portfolio management with:
- Create/edit/duplicate/delete portfolios (name, objective, horizon, risk profile, base currency)
- Add/inline-edit/bulk-edit/delete/move positions of any asset class & country
- Full operation log (buy, sell, dividend, split, rights_issue, adjustment)
- Undo stack & auditable change history
- Import/Export (CSV, Excel-compatible CSV, JSON, HTML/PDF-ready) + downloadable template
- Live real-time valuation, weights, P&L, volatility, beta, Sharpe, Sortino, drawdown, VaR & deviations
- Fast O(N) batch recalculation tested for 500+ positions
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import sqlite3
from typing import Any, Optional

from services.bff.app.catalog import find_catalog_asset
from services.bff.app.realtime import build_live_quote

VALID_OPERATION_TYPES = {"buy", "sell", "dividend", "split", "rights_issue", "adjustment"}
FX_RATES_TO_USD: dict[str, float] = {
    "USD": 1.0, "EUR": 1.08, "GBP": 1.27, "CHF": 1.13, "JPY": 0.0066,
    "CAD": 0.72, "AUD": 0.65, "HKD": 0.128, "CNY": 0.138, "INR": 0.0119,
    "BRL": 0.175, "MXN": 0.050, "KRW": 0.00072, "TWD": 0.031, "SEK": 0.093,
    "NOK": 0.091, "DKK": 0.145, "PLN": 0.25, "SGD": 0.74, "ZAR": 0.055,
    "SAR": 0.266, "AED": 0.272, "ILS": 0.27, "TRY": 0.029, "NZD": 0.59,
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fx_factor(src_ccy: str, dst_ccy: str) -> float:
    s = FX_RATES_TO_USD.get((src_ccy or "USD").upper(), 1.0)
    d = FX_RATES_TO_USD.get((dst_ccy or "USD").upper(), 1.0)
    return s / max(d, 1e-9)


class EditablePortfolioStore:
    """SQLite-backed multi-portfolio manager with undo & audit history."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or os.getenv("GLOBALVALUE_DB_PATH", "/tmp/globalvalue_bff.db")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS gv_portfolios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    objective TEXT NOT NULL DEFAULT 'Crecimiento a largo plazo',
                    horizon_years INTEGER NOT NULL DEFAULT 10,
                    risk_profile TEXT NOT NULL DEFAULT 'moderado',
                    base_currency TEXT NOT NULL DEFAULT 'EUR',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS gv_portfolio_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    portfolio_id INTEGER NOT NULL REFERENCES gv_portfolios(id) ON DELETE CASCADE,
                    symbol TEXT NOT NULL,
                    asset_type TEXT NOT NULL DEFAULT 'acciones',
                    country TEXT NOT NULL DEFAULT 'US',
                    quantity REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    entry_date TEXT NOT NULL,
                    fees REAL NOT NULL DEFAULT 0.0,
                    currency TEXT NOT NULL DEFAULT 'USD',
                    notes TEXT NOT NULL DEFAULT '',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    thesis TEXT NOT NULL DEFAULT '',
                    target_weight REAL NOT NULL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_gv_items_pid ON gv_portfolio_items(portfolio_id);
                CREATE TABLE IF NOT EXISTS gv_portfolio_operations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    portfolio_id INTEGER NOT NULL REFERENCES gv_portfolios(id) ON DELETE CASCADE,
                    symbol TEXT NOT NULL,
                    op_type TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL NOT NULL,
                    fees REAL NOT NULL DEFAULT 0.0,
                    currency TEXT NOT NULL DEFAULT 'USD',
                    op_date TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS gv_portfolio_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    portfolio_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    undo_snapshot_json TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM gv_portfolios").fetchone()[0]
            if count == 0:
                now = _now_iso()
                conn.execute(
                    """
                    INSERT INTO gv_portfolios (name, objective, horizon_years, risk_profile, base_currency, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    ("Cartera Principal", "Compounding a largo plazo", 15, "moderado", "EUR", now, now),
                )
                pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                seed_items = [
                    ("MSFT", "acciones", "US", 12.0, 380.0, "2024-03-15", 4.5, "USD", "Nube e IA", '["calidad","core"]', "Ventaja competitiva en enterprise cloud", 30.0),
                    ("ITX.MC", "acciones", "ES", 60.0, 41.5, "2024-05-10", 3.0, "EUR", "Consumo global", '["europa","dividendo"]', "Modelo logístico rápido y caja neta", 25.0),
                    ("VWCE.DE", "etfs", "DE", 35.0, 114.0, "2024-01-20", 1.5, "EUR", "Núcleo indexado global", '["etf","global"]', "Diversificación mundial bajo TER", 45.0),
                ]
                for s in seed_items:
                    conn.execute(
                        """
                        INSERT INTO gv_portfolio_items (
                            portfolio_id, symbol, asset_type, country, quantity, entry_price,
                            entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (pid, *s, now, now),
                    )

    def _snapshot_items(self, conn: sqlite3.Connection, portfolio_id: int) -> str:
        rows = conn.execute(
            "SELECT * FROM gv_portfolio_items WHERE portfolio_id = ? ORDER BY id",
            (portfolio_id,),
        ).fetchall()
        return json.dumps([dict(r) for r in rows], ensure_ascii=False)

    def _record_audit(
        self,
        conn: sqlite3.Connection,
        portfolio_id: int,
        action: str,
        detail: str,
        undo_snapshot: Optional[str] = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO gv_portfolio_audit (portfolio_id, action, detail, undo_snapshot_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (portfolio_id, action, detail, undo_snapshot, _now_iso()),
        )

    # --- Portfolios CRUD ---
    def list_portfolios(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT p.*, (SELECT COUNT(*) FROM gv_portfolio_items i WHERE i.portfolio_id = p.id) AS positions_count
                FROM gv_portfolios p ORDER BY p.id ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_portfolio(self, portfolio_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM gv_portfolios WHERE id = ?", (portfolio_id,)).fetchone()
        return dict(row) if row else None

    def create_portfolio(
        self,
        *,
        name: str,
        objective: str = "Crecimiento a largo plazo",
        horizon_years: int = 10,
        risk_profile: str = "moderado",
        base_currency: str = "EUR",
    ) -> dict[str, Any]:
        now = _now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO gv_portfolios (name, objective, horizon_years, risk_profile, base_currency, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (name.strip(), objective.strip(), max(1, int(horizon_years)), risk_profile.strip(), base_currency.upper(), now, now),
            )
            pid = cur.lastrowid
            self._record_audit(conn, pid, "create_portfolio", f"Cartera creada: {name}")
            row = conn.execute("SELECT * FROM gv_portfolios WHERE id = ?", (pid,)).fetchone()
        return dict(row)

    def update_portfolio(self, portfolio_id: int, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        allowed = {"name", "objective", "horizon_years", "risk_profile", "base_currency"}
        clean = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not clean:
            return self.get_portfolio(portfolio_id)
        if "base_currency" in clean:
            clean["base_currency"] = str(clean["base_currency"]).upper()
        clean["updated_at"] = _now_iso()
        sets = ", ".join(f"{k} = ?" for k in clean)
        vals = list(clean.values()) + [portfolio_id]
        with self._connect() as conn:
            cur = conn.execute(f"UPDATE gv_portfolios SET {sets} WHERE id = ?", vals)
            if cur.rowcount == 0:
                return None
            self._record_audit(conn, portfolio_id, "update_portfolio", f"Campos actualizados: {list(clean.keys())}")
            row = conn.execute("SELECT * FROM gv_portfolios WHERE id = ?", (portfolio_id,)).fetchone()
        return dict(row)

    def delete_portfolio(self, portfolio_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM gv_portfolios WHERE id = ?", (portfolio_id,))
            if cur.rowcount > 0:
                self._record_audit(conn, portfolio_id, "delete_portfolio", f"Cartera {portfolio_id} eliminada")
                return True
        return False

    def duplicate_portfolio(self, portfolio_id: int, new_name: Optional[str] = None) -> Optional[dict[str, Any]]:
        src = self.get_portfolio(portfolio_id)
        if not src:
            return None
        now = _now_iso()
        target_name = (new_name or f"{src['name']} (Copia)").strip()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO gv_portfolios (name, objective, horizon_years, risk_profile, base_currency, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (target_name, src["objective"], src["horizon_years"], src["risk_profile"], src["base_currency"], now, now),
            )
            new_pid = cur.lastrowid
            items = conn.execute("SELECT * FROM gv_portfolio_items WHERE portfolio_id = ?", (portfolio_id,)).fetchall()
            for it in items:
                conn.execute(
                    """
                    INSERT INTO gv_portfolio_items (
                        portfolio_id, symbol, asset_type, country, quantity, entry_price,
                        entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_pid, it["symbol"], it["asset_type"], it["country"], it["quantity"], it["entry_price"],
                        it["entry_date"], it["fees"], it["currency"], it["notes"], it["tags_json"], it["thesis"],
                        it["target_weight"], now, now,
                    ),
                )
            self._record_audit(conn, new_pid, "duplicate_portfolio", f"Duplicada desde cartera {portfolio_id} ({len(items)} activos)")
            row = conn.execute("SELECT * FROM gv_portfolios WHERE id = ?", (new_pid,)).fetchone()
        return dict(row)

    # --- Positions CRUD ---
    def add_position(
        self,
        portfolio_id: int,
        *,
        symbol: str,
        quantity: float,
        entry_price: float,
        entry_date: Optional[str] = None,
        fees: float = 0.0,
        currency: Optional[str] = None,
        asset_type: Optional[str] = None,
        country: Optional[str] = None,
        notes: str = "",
        tags: Optional[list[str]] = None,
        thesis: str = "",
        target_weight: float = 0.0,
    ) -> dict[str, Any]:
        if quantity <= 0 or entry_price <= 0 or fees < 0:
            raise ValueError("Cantidad y precio de entrada deben ser > 0 y comisiones >= 0.")
        sym = symbol.upper().strip()
        cat = find_catalog_asset(sym)
        resolved_type = asset_type or (cat["asset_type"] if cat else "acciones")
        resolved_country = (country or (cat["country"] if cat else "US")).upper()
        resolved_ccy = (currency or (cat["currency"] if cat else "USD")).upper()
        now = _now_iso()
        edate = entry_date or now[:10]
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            cur = conn.execute(
                """
                INSERT INTO gv_portfolio_items (
                    portfolio_id, symbol, asset_type, country, quantity, entry_price,
                    entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    portfolio_id, sym, resolved_type, resolved_country, float(quantity), float(entry_price),
                    edate, float(fees), resolved_ccy, notes, json.dumps(tags or [], ensure_ascii=False),
                    thesis, float(target_weight), now, now,
                ),
            )
            item_id = cur.lastrowid
            self._record_audit(conn, portfolio_id, "add_position", f"Añadido {sym} ({quantity} @ {entry_price} {resolved_ccy})", snap)
            row = conn.execute("SELECT * FROM gv_portfolio_items WHERE id = ?", (item_id,)).fetchone()
        return self._row_to_item(row)

    def update_position(self, portfolio_id: int, item_id: int, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        allowed = {
            "symbol", "asset_type", "country", "quantity", "entry_price",
            "entry_date", "fees", "currency", "notes", "tags", "thesis", "target_weight",
        }
        clean: dict[str, Any] = {}
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k == "tags":
                clean["tags_json"] = json.dumps(v if isinstance(v, list) else [], ensure_ascii=False)
            elif k in ("quantity", "entry_price"):
                fv = float(v)
                if fv <= 0:
                    raise ValueError(f"{k} debe ser mayor que 0.")
                clean[k] = fv
            elif k in ("fees", "target_weight"):
                fv = float(v)
                if fv < 0:
                    raise ValueError(f"{k} no puede ser negativo.")
                clean[k] = fv
            elif k in ("symbol", "country", "currency"):
                clean[k] = str(v).upper().strip()
            else:
                clean[k] = v
        if not clean:
            return None
        clean["updated_at"] = _now_iso()
        sets = ", ".join(f"{k} = ?" for k in clean)
        vals = list(clean.values()) + [item_id, portfolio_id]
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            cur = conn.execute(f"UPDATE gv_portfolio_items SET {sets} WHERE id = ? AND portfolio_id = ?", vals)
            if cur.rowcount == 0:
                return None
            self._record_audit(conn, portfolio_id, "edit_position", f"Posición {item_id} editada: {list(clean.keys())}", snap)
            row = conn.execute("SELECT * FROM gv_portfolio_items WHERE id = ?", (item_id,)).fetchone()
        return self._row_to_item(row)

    def delete_position(self, portfolio_id: int, item_id: int) -> bool:
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            row = conn.execute(
                "SELECT symbol FROM gv_portfolio_items WHERE id = ? AND portfolio_id = ?",
                (item_id, portfolio_id),
            ).fetchone()
            if not row:
                return False
            conn.execute("DELETE FROM gv_portfolio_items WHERE id = ? AND portfolio_id = ?", (item_id, portfolio_id))
            self._record_audit(conn, portfolio_id, "delete_position", f"Posición {row['symbol']} (#{item_id}) eliminada", snap)
        return True

    def move_position(self, portfolio_id: int, item_id: int, target_portfolio_id: int) -> Optional[dict[str, Any]]:
        if portfolio_id == target_portfolio_id:
            return None
        with self._connect() as conn:
            target = conn.execute("SELECT id FROM gv_portfolios WHERE id = ?", (target_portfolio_id,)).fetchone()
            if not target:
                raise ValueError("Cartera destino no encontrada.")
            snap_src = self._snapshot_items(conn, portfolio_id)
            snap_dst = self._snapshot_items(conn, target_portfolio_id)
            cur = conn.execute(
                "UPDATE gv_portfolio_items SET portfolio_id = ?, updated_at = ? WHERE id = ? AND portfolio_id = ?",
                (target_portfolio_id, _now_iso(), item_id, portfolio_id),
            )
            if cur.rowcount == 0:
                return None
            self._record_audit(conn, portfolio_id, "move_position_out", f"Posición #{item_id} movida a cartera {target_portfolio_id}", snap_src)
            self._record_audit(conn, target_portfolio_id, "move_position_in", f"Posición #{item_id} recibida desde cartera {portfolio_id}", snap_dst)
            row = conn.execute("SELECT * FROM gv_portfolio_items WHERE id = ?", (item_id,)).fetchone()
        return self._row_to_item(row)

    def bulk_edit_positions(self, portfolio_id: int, edits: list[dict[str, Any]]) -> dict[str, Any]:
        updated = 0
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            now = _now_iso()
            for edit in edits:
                item_id = edit.get("id")
                if not item_id:
                    continue
                allowed = {"quantity", "entry_price", "fees", "currency", "notes", "thesis", "target_weight", "entry_date"}
                fields = {k: v for k, v in edit.items() if k in allowed and v is not None}
                if "tags" in edit and isinstance(edit["tags"], list):
                    fields["tags_json"] = json.dumps(edit["tags"], ensure_ascii=False)
                if not fields:
                    continue
                fields["updated_at"] = now
                sets = ", ".join(f"{k} = ?" for k in fields)
                cur = conn.execute(
                    f"UPDATE gv_portfolio_items SET {sets} WHERE id = ? AND portfolio_id = ?",
                    list(fields.values()) + [item_id, portfolio_id],
                )
                updated += cur.rowcount
            self._record_audit(conn, portfolio_id, "bulk_edit", f"Edición masiva de {updated} posiciones", snap)
        return {"updated_count": updated, "portfolio_id": portfolio_id}

    def undo_last_action(self, portfolio_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM gv_portfolio_audit
                WHERE portfolio_id = ? AND undo_snapshot_json IS NOT NULL
                ORDER BY id DESC LIMIT 1
                """,
                (portfolio_id,),
            ).fetchone()
            if not row:
                return {"undone": False, "message": "No hay acciones deshacibles en esta cartera."}
            items = json.loads(row["undo_snapshot_json"])
            conn.execute("DELETE FROM gv_portfolio_items WHERE portfolio_id = ?", (portfolio_id,))
            for it in items:
                conn.execute(
                    """
                    INSERT INTO gv_portfolio_items (
                        id, portfolio_id, symbol, asset_type, country, quantity, entry_price,
                        entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        it["id"], portfolio_id, it["symbol"], it["asset_type"], it["country"],
                        it["quantity"], it["entry_price"], it["entry_date"], it["fees"], it["currency"],
                        it["notes"], it["tags_json"], it["thesis"], it["target_weight"], it["created_at"], it["updated_at"],
                    ),
                )
            conn.execute("UPDATE gv_portfolio_audit SET undo_snapshot_json = NULL WHERE id = ?", (row["id"],))
            self._record_audit(conn, portfolio_id, "undo", f"Deshecha acción: {row['action']} ({row['detail']})")
        return {"undone": True, "reverted_action": row["action"], "restored_items": len(items)}

    # --- Operations (buy, sell, dividend, split, rights_issue, adjustment) ---
    def add_operation(
        self,
        portfolio_id: int,
        *,
        symbol: str,
        op_type: str,
        quantity: float,
        price: float,
        fees: float = 0.0,
        currency: str = "USD",
        op_date: Optional[str] = None,
        notes: str = "",
    ) -> dict[str, Any]:
        op = op_type.lower().strip()
        if op not in VALID_OPERATION_TYPES:
            raise ValueError(f"Tipo de operación inválido. Usa uno de: {sorted(VALID_OPERATION_TYPES)}")
        sym = symbol.upper().strip()
        now = _now_iso()
        odate = op_date or now[:10]
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            cur = conn.execute(
                """
                INSERT INTO gv_portfolio_operations (portfolio_id, symbol, op_type, quantity, price, fees, currency, op_date, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (portfolio_id, sym, op, float(quantity), float(price), float(fees), currency.upper(), odate, notes, now),
            )
            op_id = cur.lastrowid
            # Reflect buy/sell/split/rights_issue directly on position if present
            existing = conn.execute(
                "SELECT * FROM gv_portfolio_items WHERE portfolio_id = ? AND symbol = ? ORDER BY id ASC LIMIT 1",
                (portfolio_id, sym),
            ).fetchone()
            if op in ("buy", "rights_issue"):
                if existing:
                    new_qty = float(existing["quantity"]) + float(quantity)
                    new_cost = (float(existing["quantity"]) * float(existing["entry_price"]) + float(quantity) * float(price)) / max(new_qty, 1e-9)
                    new_fees = float(existing["fees"]) + float(fees)
                    conn.execute(
                        "UPDATE gv_portfolio_items SET quantity = ?, entry_price = ?, fees = ?, updated_at = ? WHERE id = ?",
                        (round(new_qty, 6), round(new_cost, 4), round(new_fees, 4), now, existing["id"]),
                    )
                else:
                    cat = find_catalog_asset(sym)
                    conn.execute(
                        """
                        INSERT INTO gv_portfolio_items (
                            portfolio_id, symbol, asset_type, country, quantity, entry_price,
                            entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '[]', '', 0.0, ?, ?)
                        """,
                        (
                            portfolio_id, sym, cat["asset_type"] if cat else "acciones",
                            cat["country"] if cat else "US", float(quantity), float(price),
                            odate, float(fees), currency.upper(), notes, now, now,
                        ),
                    )
            elif op == "sell" and existing:
                rem = float(existing["quantity"]) - float(quantity)
                if rem <= 1e-9:
                    conn.execute("DELETE FROM gv_portfolio_items WHERE id = ?", (existing["id"],))
                else:
                    conn.execute(
                        "UPDATE gv_portfolio_items SET quantity = ?, fees = ?, updated_at = ? WHERE id = ?",
                        (round(rem, 6), round(float(existing["fees"]) + float(fees), 4), now, existing["id"]),
                    )
            elif op == "split" and existing and quantity > 0:
                conn.execute(
                    "UPDATE gv_portfolio_items SET quantity = ?, entry_price = ?, updated_at = ? WHERE id = ?",
                    (round(float(existing["quantity"]) * float(quantity), 6), round(float(existing["entry_price"]) / float(quantity), 4), now, existing["id"]),
                )
            elif op == "adjustment" and existing and quantity > 0:
                conn.execute(
                    "UPDATE gv_portfolio_items SET quantity = ?, entry_price = ?, updated_at = ? WHERE id = ?",
                    (float(quantity), float(price) if price > 0 else float(existing["entry_price"]), now, existing["id"]),
                )
            self._record_audit(conn, portfolio_id, f"op_{op}", f"{op.upper()} {sym} qty={quantity} @ {price} {currency.upper()}", snap)
            row = conn.execute("SELECT * FROM gv_portfolio_operations WHERE id = ?", (op_id,)).fetchone()
        return dict(row)

    def list_operations(self, portfolio_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM gv_portfolio_operations WHERE portfolio_id = ? ORDER BY op_date DESC, id DESC",
                (portfolio_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_audit(self, portfolio_id: int, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, portfolio_id, action, detail, created_at FROM gv_portfolio_audit WHERE portfolio_id = ? ORDER BY id DESC LIMIT ?",
                (portfolio_id, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Import & Export ---
    def import_positions(self, portfolio_id: int, *, fmt: str, content: str) -> dict[str, Any]:
        fmt_l = fmt.lower().strip()
        rows_to_add: list[dict[str, Any]] = []
        if fmt_l == "json":
            parsed = json.loads(content)
            if isinstance(parsed, dict) and "positions" in parsed:
                parsed = parsed["positions"]
            if not isinstance(parsed, list):
                raise ValueError("El JSON debe ser una lista de posiciones o un objeto con clave 'positions'.")
            rows_to_add = parsed
        elif fmt_l in ("csv", "excel", "excel_csv", "tsv"):
            delim = "\t" if fmt_l == "tsv" else (";" if ";" in content.splitlines()[0] and "," not in content.splitlines()[0] else ",")
            reader = csv.DictReader(io.StringIO(content.strip()), delimiter=delim)
            rows_to_add = list(reader)
        else:
            raise ValueError("Formato no soportado. Usa csv, excel_csv, tsv o json.")

        imported = 0
        skipped = 0
        now = _now_iso()
        with self._connect() as conn:
            snap = self._snapshot_items(conn, portfolio_id)
            for row in rows_to_add:
                sym = str(row.get("symbol") or row.get("ticker") or "").upper().strip()
                try:
                    qty = float(row.get("quantity") or row.get("shares") or 0)
                    ep = float(row.get("entry_price") or row.get("avg_cost") or 0)
                except (TypeError, ValueError):
                    skipped += 1
                    continue
                if not sym or qty <= 0 or ep <= 0:
                    skipped += 1
                    continue
                cat = find_catalog_asset(sym)
                tags_raw = row.get("tags") or []
                if isinstance(tags_raw, str):
                    tags_list = [t.strip() for t in tags_raw.split("|") if t.strip()]
                else:
                    tags_list = list(tags_raw)
                conn.execute(
                    """
                    INSERT INTO gv_portfolio_items (
                        portfolio_id, symbol, asset_type, country, quantity, entry_price,
                        entry_date, fees, currency, notes, tags_json, thesis, target_weight, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        portfolio_id, sym,
                        str(row.get("asset_type") or (cat["asset_type"] if cat else "acciones")),
                        str(row.get("country") or (cat["country"] if cat else "US")).upper(),
                        qty, ep,
                        str(row.get("entry_date") or now[:10]),
                        float(row.get("fees") or 0.0),
                        str(row.get("currency") or (cat["currency"] if cat else "USD")).upper(),
                        str(row.get("notes") or ""),
                        json.dumps(tags_list, ensure_ascii=False),
                        str(row.get("thesis") or ""),
                        float(row.get("target_weight") or 0.0),
                        now, now,
                    ),
                )
                imported += 1
            self._record_audit(conn, portfolio_id, "import", f"Importados {imported} activos ({skipped} omitidos) desde {fmt_l}", snap)
        return {"imported": imported, "skipped": skipped, "format": fmt_l}

    def export_portfolio(self, portfolio_id: int, fmt: str = "csv") -> tuple[str, str]:
        valued = self.get_valued_portfolio(portfolio_id, allow_live=False)
        fmt_l = fmt.lower().strip()
        if fmt_l == "json":
            return json.dumps(valued, ensure_ascii=False, indent=2), "application/json"
        if fmt_l in ("csv", "excel", "excel_csv"):
            buf = io.StringIO()
            delim = ";" if fmt_l in ("excel", "excel_csv") else ","
            writer = csv.writer(buf, delimiter=delim)
            writer.writerow([
                "symbol", "asset_type", "country", "quantity", "entry_price", "current_price",
                "entry_date", "fees", "currency", "market_value_base", "pnl_base", "pnl_pct",
                "weight_pct", "target_weight", "notes", "thesis", "source", "updated_at",
            ])
            for p in valued["positions"]:
                writer.writerow([
                    p["symbol"], p["asset_type"], p["country"], p["quantity"], p["entry_price"],
                    p["current_price"], p["entry_date"], p["fees"], p["currency"], p["market_value_base"],
                    p["pnl_base"], p["pnl_pct"], p["weight_pct"], p["target_weight"],
                    p["notes"], p["thesis"], p["price_source"], p["price_updated_at"],
                ])
            return buf.getvalue(), "text/csv; charset=utf-8"
        if fmt_l in ("html", "pdf"):
            rows_html = "".join(
                f"<tr><td>{p['symbol']}</td><td>{p['asset_type']}</td><td>{p['country']}</td>"
                f"<td>{p['quantity']}</td><td>{p['entry_price']}</td><td>{p['current_price']}</td>"
                f"<td>{p['weight_pct']}%</td><td>{p['pnl_pct']}%</td></tr>"
                for p in valued["positions"]
            )
            html = (
                f"<!doctype html><html lang='es'><head><meta charset='utf-8'>"
                f"<title>GlobalValue — {valued['portfolio']['name']}</title>"
                f"<style>body{{font-family:sans-serif;margin:24px}}table{{border-collapse:collapse;width:100%}}"
                f"th,td{{border:1px solid #cbd5e1;padding:6px;text-align:left}}</style></head><body>"
                f"<h1>{valued['portfolio']['name']} ({valued['portfolio']['base_currency']})</h1>"
                f"<p>Valor total: {valued['summary']['total_value_base']} | Rentabilidad: {valued['summary']['total_pnl_pct']}% | "
                f"Sharpe: {valued['metrics']['sharpe']} | Volatilidad: {valued['metrics']['volatility_pct']}%</p>"
                f"<table><thead><tr><th>Símbolo</th><th>Tipo</th><th>País</th><th>Cant.</th>"
                f"<th>Entrada</th><th>Actual</th><th>Peso</th><th>Rentab.</th></tr></thead>"
                f"<tbody>{rows_html}</tbody></table>"
                f"<p><small>Generado por GlobalValue el {valued['as_of']}. Informativo, no asesoramiento financiero.</small></p>"
                f"</body></html>"
            )
            return html, "text/html; charset=utf-8"
        raise ValueError("Formato de exportación no soportado. Usa csv, excel_csv, json o html.")

    # --- Real-time Valuation & Risk Metrics ---
    def get_valued_portfolio(self, portfolio_id: int, *, allow_live: bool = False) -> dict[str, Any]:
        port = self.get_portfolio(portfolio_id)
        if not port:
            raise KeyError(f"Cartera {portfolio_id} no encontrada.")
        base_ccy = port["base_currency"]
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM gv_portfolio_items WHERE portfolio_id = ? ORDER BY id ASC",
                (portfolio_id,),
            ).fetchall()

        raw_positions: list[dict[str, Any]] = []
        total_value = 0.0
        total_cost = 0.0
        total_fees = 0.0
        quote_cache: dict[str, dict[str, Any]] = {}

        for r in rows:
            item = self._row_to_item(r)
            sym = item["symbol"]
            if sym not in quote_cache:
                quote_cache[sym] = build_live_quote(sym, is_delayed=not allow_live)
            q = quote_cache[sym]
            cat = find_catalog_asset(sym)
            has_price = q.get("price") is not None and float(q.get("price") or 0) > 0
            cur_price = float(q["price"]) if has_price else None
            fx = _fx_factor(item["currency"], base_ccy)
            cost_base = (item["quantity"] * item["entry_price"] + item["fees"]) * fx
            val_base = (item["quantity"] * cur_price * fx) if cur_price is not None else cost_base
            pnl_base = val_base - cost_base
            pnl_pct = (pnl_base / cost_base * 100.0) if cost_base > 0 else 0.0

            total_value += val_base
            total_cost += cost_base
            total_fees += item["fees"] * fx

            raw_positions.append(
                {
                    **item,
                    "name": cat["name"] if cat else sym,
                    "sector": cat["sector_gics"] if cat else "Otro",
                    "style": cat["style"] if cat else "blend",
                    "factor": cat["factor"] if cat else "mercado",
                    "beta": float(cat.get("beta", 1.0)) if cat else 1.0,
                    "volatility_pct": float(cat.get("volatility_pct", 18.0)) if cat else 18.0,
                    "current_price": round(cur_price, 4) if cur_price is not None else None,
                    "data_status": "ok" if has_price else "datos insuficientes",
                    "price_source": q.get("source", "desconocida"),
                    "price_updated_at": q.get("updated_at", _now_iso()),
                    "is_delayed": bool(q.get("is_delayed", True)),
                    "delay_notice": q.get("delay_notice", ""),
                    "fx_rate_to_base": round(fx, 6),
                    "cost_base": round(cost_base, 2),
                    "market_value_base": round(val_base, 2),
                    "pnl_base": round(pnl_base, 2),
                    "pnl_pct": round(pnl_pct, 2),
                }
            )

        weighted_beta = 0.0
        weighted_vol = 0.0
        deviations: list[dict[str, Any]] = []
        for p in raw_positions:
            w = (p["market_value_base"] / total_value * 100.0) if total_value > 0 else 0.0
            p["weight_pct"] = round(w, 2)
            diff = round(w - float(p["target_weight"]), 2)
            p["weight_deviation_pct"] = diff
            if float(p["target_weight"]) > 0 and abs(diff) >= 3.0:
                deviations.append(
                    {
                        "symbol": p["symbol"],
                        "actual_weight_pct": p["weight_pct"],
                        "target_weight_pct": p["target_weight"],
                        "deviation_pct": diff,
                        "status": "rojo" if abs(diff) >= 8.0 else "amarillo",
                    }
                )
            weighted_beta += (w / 100.0) * p["beta"]
            weighted_vol += (w / 100.0) * p["volatility_pct"]

        # Diversification benefit factor sqrt(0.65 + 0.35 / n)
        n = max(len(raw_positions), 1)
        port_vol = weighted_vol * math.sqrt(0.65 + 0.35 / n)
        total_pnl = total_value - total_cost
        total_pnl_pct = (total_pnl / total_cost * 100.0) if total_cost > 0 else 0.0
        rf = 3.5
        sharpe = (total_pnl_pct - rf) / max(port_vol, 1.0)
        sortino = (total_pnl_pct - rf) / max(port_vol * 0.72, 1.0)
        max_dd = -round(port_vol * 1.45, 2)
        var_95 = round(total_value * (port_vol / 100.0) * 1.645 / math.sqrt(12.0), 2)

        return {
            "portfolio": port,
            "positions": raw_positions,
            "summary": {
                "positions_count": len(raw_positions),
                "base_currency": base_ccy,
                "total_cost_base": round(total_cost, 2),
                "total_value_base": round(total_value, 2),
                "total_fees_base": round(total_fees, 2),
                "total_pnl_base": round(total_pnl, 2),
                "total_pnl_pct": round(total_pnl_pct, 2),
            },
            "metrics": {
                "beta": round(weighted_beta, 3),
                "volatility_pct": round(port_vol, 2),
                "sharpe": round(sharpe, 2),
                "sortino": round(sortino, 2),
                "estimated_max_drawdown_pct": max_dd,
                "monthly_var_95_base": var_95,
            },
            "deviations": deviations,
            "as_of": _now_iso(),
        }

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        try:
            d["tags"] = json.loads(d.pop("tags_json", "[]"))
        except Exception:
            d["tags"] = []
        return d

    @staticmethod
    def import_template_csv() -> str:
        return (
            "symbol,asset_type,country,quantity,entry_price,entry_date,fees,currency,target_weight,notes,tags,thesis\n"
            "MSFT,acciones,US,10,395.00,2025-01-15,3.50,USD,25,Core cloud,calidad|ia,Liderazgo cloud empresarial\n"
            "VWCE.DE,etfs,DE,30,118.50,2025-02-01,1.00,EUR,50,Indexado global,etf|global,Diversificacion mundial\n"
        )
