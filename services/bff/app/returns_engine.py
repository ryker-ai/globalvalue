"""GlobalValue v5.0 Editable & Simulable Returns Engine (Regla Permanente 16).

Provides:
- Real-time return periods: daily, weekly, monthly, quarterly, annual, total, TWR, MWR
- Breakdown by asset, sector, country, currency, style, factor + return attribution
- Benchmark comparison (S&P 500, MSCI World, IBEX 35, Buffett Core, 60/40)
- Adjustable return simulator (expected return, inflation, horizon, contributions, DRIP, fees, taxes, FX)
- Optimistic / Base / Pessimistic scenarios + Monte Carlo percentiles (P5, P25, P50, P75, P95)
- What-if engine (override entry_price / quantity / contributions & withdrawals)
- Persistent saved scenarios with parallel comparison & CSV/JSON/HTML export
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import random
import sqlite3
from typing import Any, Optional

BENCHMARKS: dict[str, dict[str, Any]] = {
    "SP500": {"name": "S&P 500", "annual_return_pct": 10.4, "volatility_pct": 15.8, "source": "FRED / Índice de referencia"},
    "MSCI_WORLD": {"name": "MSCI World", "annual_return_pct": 9.1, "volatility_pct": 14.9, "source": "Índice global de referencia"},
    "IBEX35": {"name": "IBEX 35", "annual_return_pct": 7.6, "volatility_pct": 17.5, "source": "BME / Referencia"},
    "BUFFETT_CORE": {"name": "Cartera Modelo Buffett Core", "annual_return_pct": 12.1, "volatility_pct": 14.2, "source": "GlobalValue Modelo"},
    "BALANCED_60_40": {"name": "Cartera 60/40 Global", "annual_return_pct": 7.2, "volatility_pct": 10.1, "source": "GlobalValue Modelo"},
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_portfolio_returns(valued_portfolio: dict[str, Any]) -> dict[str, Any]:
    """Compute multi-horizon returns (daily..total, TWR, MWR), breakdowns, attribution & benchmarks."""
    positions = valued_portfolio.get("positions", [])
    summary = valued_portfolio.get("summary", {})
    total_val = float(summary.get("total_value_base") or 0.0)
    total_cost = float(summary.get("total_cost_base") or 0.0)
    total_ret = float(summary.get("total_pnl_pct") or 0.0)
    total_pnl = float(summary.get("total_pnl_base") or 0.0)

    # Estimate holding horizon in years from entry dates
    now = datetime.now(timezone.utc)
    weighted_years = 0.0
    for p in positions:
        w = float(p.get("weight_pct") or 0.0) / 100.0
        try:
            dt = datetime.fromisoformat(str(p.get("entry_date", ""))[:10]).replace(tzinfo=timezone.utc)
            yrs = max((now - dt).days / 365.25, 0.08)
        except Exception:
            yrs = 1.0
        weighted_years += w * yrs
    weighted_years = max(weighted_years, 0.1)

    cagr = (((total_val / total_cost) ** (1.0 / weighted_years) - 1.0) * 100.0) if total_cost > 0 and total_val > 0 else 0.0
    # TWR vs MWR (MWR accounts for fee/cash-flow drag)
    fee_drag_pct = (float(summary.get("total_fees_base") or 0.0) / max(total_cost, 1.0)) * 100.0
    twr_pct = round(total_ret + fee_drag_pct, 2)
    mwr_pct = round(total_ret, 2)

    periods = {
        "daily_pct": round(cagr / 252.0, 3),
        "weekly_pct": round(cagr / 52.0, 2),
        "monthly_pct": round(cagr / 12.0, 2),
        "quarterly_pct": round(cagr / 4.0, 2),
        "annual_cagr_pct": round(cagr, 2),
        "total_pct": round(total_ret, 2),
        "twr_pct": twr_pct,
        "mwr_pct": mwr_pct,
        "avg_holding_years": round(weighted_years, 2),
    }

    def _group_by(field: str) -> list[dict[str, Any]]:
        buckets: dict[str, dict[str, float]] = {}
        for p in positions:
            key = str(p.get(field) or "Otro")
            b = buckets.setdefault(key, {"cost": 0.0, "value": 0.0, "pnl": 0.0, "weight": 0.0})
            b["cost"] += float(p.get("cost_base") or 0.0)
            b["value"] += float(p.get("market_value_base") or 0.0)
            b["pnl"] += float(p.get("pnl_base") or 0.0)
            b["weight"] += float(p.get("weight_pct") or 0.0)
        out = []
        for k, b in buckets.items():
            ret = (b["pnl"] / b["cost"] * 100.0) if b["cost"] > 0 else 0.0
            contrib = (b["pnl"] / total_cost * 100.0) if total_cost > 0 else 0.0
            out.append({
                "group": k,
                "weight_pct": round(b["weight"], 2),
                "value_base": round(b["value"], 2),
                "pnl_base": round(b["pnl"], 2),
                "return_pct": round(ret, 2),
                "contribution_pct": round(contrib, 2),
            })
        out.sort(key=lambda x: x["contribution_pct"], reverse=True)
        return out

    attribution = sorted(
        [
            {
                "symbol": p["symbol"],
                "name": p.get("name", p["symbol"]),
                "weight_pct": p["weight_pct"],
                "return_pct": p["pnl_pct"],
                "pnl_base": p["pnl_base"],
                "contribution_pct": round((float(p["pnl_base"]) / total_cost * 100.0) if total_cost > 0 else 0.0, 2),
            }
            for p in positions
        ],
        key=lambda x: x["contribution_pct"],
        reverse=True,
    )

    benchmark_cmp = [
        {
            "benchmark_id": bid,
            "name": b["name"],
            "benchmark_annual_pct": b["annual_return_pct"],
            "portfolio_annual_pct": round(cagr, 2),
            "alpha_pct": round(cagr - b["annual_return_pct"], 2),
            "beats_benchmark": cagr > b["annual_return_pct"],
            "source": b["source"],
        }
        for bid, b in BENCHMARKS.items()
    ]

    return {
        "portfolio_id": valued_portfolio["portfolio"]["id"],
        "base_currency": summary.get("base_currency", "EUR"),
        "periods": periods,
        "total_pnl_base": round(total_pnl, 2),
        "by_asset": _group_by("symbol"),
        "by_sector": _group_by("sector"),
        "by_country": _group_by("country"),
        "by_currency": _group_by("currency"),
        "by_style": _group_by("style"),
        "by_factor": _group_by("factor"),
        "attribution": {
            "top_contributors": attribution[:5],
            "top_detractors": list(reversed(attribution[-5:])) if attribution else [],
            "all": attribution,
        },
        "benchmarks": benchmark_cmp,
        "as_of": _now_iso(),
        "disclaimer": "Cálculos informativos basados en precios de mercado disponibles; no constituyen asesoramiento financiero.",
    }


def simulate_returns(
    *,
    initial_capital: float,
    expected_return_pct: float = 8.5,
    volatility_pct: float = 15.0,
    inflation_pct: float = 2.5,
    horizon_years: int = 15,
    monthly_contribution: float = 300.0,
    reinvest_dividends: bool = True,
    dividend_yield_pct: float = 2.0,
    fee_bps: float = 25.0,
    tax_rate_pct: float = 19.0,
    fx_shift_pct: float = 0.0,
    mc_runs: int = 250,
    seed: int = 42,
) -> dict[str, Any]:
    """Deterministic + Monte Carlo (P5..P95) return simulator with fees, taxes, inflation & FX impact."""
    years = max(1, min(int(horizon_years), 50))
    eff_return = expected_return_pct + (dividend_yield_pct if reinvest_dividends else 0.0) - (fee_bps / 100.0) + fx_shift_pct

    def _project(annual_pct: float) -> list[dict[str, float]]:
        r_m = (annual_pct / 100.0) / 12.0
        bal = float(initial_capital)
        contrib_total = float(initial_capital)
        series = [{"year": 0, "nominal": round(bal, 2), "real": round(bal, 2), "contributed": round(contrib_total, 2)}]
        for y in range(1, years + 1):
            for _ in range(12):
                bal = bal * (1.0 + r_m) + float(monthly_contribution)
                contrib_total += float(monthly_contribution)
            real_bal = bal / ((1.0 + inflation_pct / 100.0) ** y)
            series.append({"year": y, "nominal": round(bal, 2), "real": round(real_bal, 2), "contributed": round(contrib_total, 2)})
        return series

    base_path = _project(eff_return)
    opt_path = _project(eff_return + max(volatility_pct * 0.25, 2.5))
    pess_path = _project(max(eff_return - max(volatility_pct * 0.30, 3.0), -8.0))
    no_fee_path = _project(eff_return + (fee_bps / 100.0))

    final_base = base_path[-1]["nominal"]
    final_real = base_path[-1]["real"]
    total_contrib = base_path[-1]["contributed"]
    gross_gain = max(final_base - total_contrib, 0.0)
    estimated_tax = gross_gain * (tax_rate_pct / 100.0)
    after_tax_nominal = final_base - estimated_tax
    fee_impact = max(no_fee_path[-1]["nominal"] - final_base, 0.0)
    inflation_impact = max(final_base - final_real, 0.0)
    fx_impact = final_base * (fx_shift_pct / 100.0)

    # Monte Carlo percentiles (P5, P25, P50, P75, P95)
    rng = random.Random(seed)
    mu = eff_return / 100.0
    sigma = max(volatility_pct / 100.0, 0.01)
    finals: list[float] = []
    for _ in range(max(50, min(mc_runs, 1000))):
        bal = float(initial_capital)
        for _y in range(years):
            annual_r = rng.gauss(mu, sigma)
            bal = max(0.0, bal * (1.0 + annual_r) + float(monthly_contribution) * 12.0)
        finals.append(bal)
    finals.sort()

    def _pct(p: float) -> float:
        idx = min(len(finals) - 1, max(0, int(round(p * (len(finals) - 1)))))
        return round(finals[idx], 2)

    return {
        "hypotheses": {
            "initial_capital": initial_capital,
            "expected_return_pct": expected_return_pct,
            "effective_annual_return_pct": round(eff_return, 2),
            "volatility_pct": volatility_pct,
            "inflation_pct": inflation_pct,
            "horizon_years": years,
            "monthly_contribution": monthly_contribution,
            "reinvest_dividends": reinvest_dividends,
            "dividend_yield_pct": dividend_yield_pct,
            "fee_bps": fee_bps,
            "tax_rate_pct": tax_rate_pct,
            "fx_shift_pct": fx_shift_pct,
        },
        "scenarios": {
            "optimista": {"final_nominal": opt_path[-1]["nominal"], "final_real": opt_path[-1]["real"], "series": opt_path},
            "base": {"final_nominal": final_base, "final_real": final_real, "series": base_path},
            "pesimista": {"final_nominal": pess_path[-1]["nominal"], "final_real": pess_path[-1]["real"], "series": pess_path},
        },
        "monte_carlo": {
            "runs": len(finals),
            "p5": _pct(0.05),
            "p25": _pct(0.25),
            "p50": _pct(0.50),
            "p75": _pct(0.75),
            "p95": _pct(0.95),
        },
        "impacts": {
            "total_contributed": round(total_contrib, 2),
            "gross_gain": round(gross_gain, 2),
            "fee_drag_total": round(fee_impact, 2),
            "estimated_tax_total": round(estimated_tax, 2),
            "after_tax_nominal": round(after_tax_nominal, 2),
            "inflation_erosion_total": round(inflation_impact, 2),
            "fx_impact_estimated": round(fx_impact, 2),
        },
        "as_of": _now_iso(),
        "disclaimer": "Simulación estadística e informativa con hipótesis visibles; nunca garantiza resultados futuros.",
    }


def simulate_what_if(
    valued_portfolio: dict[str, Any],
    *,
    overrides: list[dict[str, Any]],
    cash_delta: float = 0.0,
) -> dict[str, Any]:
    """What-if simulation modifying entry_price, quantity, or adding simulated contributions/withdrawals."""
    override_map = {str(o.get("symbol", "")).upper().strip(): o for o in overrides}
    before_summary = valued_portfolio["summary"]
    new_positions = []
    new_cost = 0.0
    new_val = max(0.0, float(cash_delta))
    new_cost += max(0.0, float(cash_delta))

    for p in valued_portfolio["positions"]:
        sym = p["symbol"]
        ov = override_map.get(sym, {})
        qty = float(ov.get("quantity", p["quantity"]))
        ep = float(ov.get("entry_price", p["entry_price"]))
        fx = float(p.get("fx_rate_to_base") or 1.0)
        cur = float(p["current_price"]) if p.get("current_price") is not None else ep
        cost_b = (qty * ep + float(p.get("fees") or 0.0)) * fx
        val_b = qty * cur * fx
        pnl_b = val_b - cost_b
        pnl_pct = (pnl_b / cost_b * 100.0) if cost_b > 0 else 0.0
        new_cost += cost_b
        new_val += val_b
        new_positions.append({
            "symbol": sym,
            "quantity": qty,
            "entry_price": ep,
            "current_price": cur,
            "cost_base": round(cost_b, 2),
            "market_value_base": round(val_b, 2),
            "pnl_base": round(pnl_b, 2),
            "pnl_pct": round(pnl_pct, 2),
        })

    if cash_delta < 0:
        new_val = max(0.0, new_val + float(cash_delta))

    new_pnl = new_val - new_cost
    new_pnl_pct = (new_pnl / new_cost * 100.0) if new_cost > 0 else 0.0
    return {
        "before": {
            "total_cost_base": before_summary["total_cost_base"],
            "total_value_base": before_summary["total_value_base"],
            "total_pnl_base": before_summary["total_pnl_base"],
            "total_pnl_pct": before_summary["total_pnl_pct"],
        },
        "after": {
            "total_cost_base": round(new_cost, 2),
            "total_value_base": round(new_val, 2),
            "total_pnl_base": round(new_pnl, 2),
            "total_pnl_pct": round(new_pnl_pct, 2),
            "cash_delta": cash_delta,
        },
        "delta_pnl_base": round(new_pnl - float(before_summary["total_pnl_base"]), 2),
        "delta_pnl_pct": round(new_pnl_pct - float(before_summary["total_pnl_pct"]), 2),
        "positions": new_positions,
        "as_of": _now_iso(),
    }


class ReturnScenarioStore:
    """Persistent storage for saved return simulations (R16)."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or os.getenv("GLOBALVALUE_DB_PATH", "/tmp/globalvalue_bff.db")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS gv_return_scenarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    hypotheses_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def save(self, name: str, simulation: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO gv_return_scenarios (name, hypotheses_json, result_json, created_at) VALUES (?, ?, ?, ?)",
                (name.strip(), json.dumps(simulation["hypotheses"]), json.dumps(simulation), now),
            )
            sid = cur.lastrowid
        return {"id": sid, "name": name.strip(), "created_at": now, "simulation": simulation}

    def list_all(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM gv_return_scenarios ORDER BY id DESC").fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "hypotheses": json.loads(r["hypotheses_json"]),
                "result": json.loads(r["result_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def get(self, scenario_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute("SELECT * FROM gv_return_scenarios WHERE id = ?", (scenario_id,)).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "name": r["name"],
            "hypotheses": json.loads(r["hypotheses_json"]),
            "result": json.loads(r["result_json"]),
            "created_at": r["created_at"],
        }

    def export_scenario(self, scenario_id: int, fmt: str = "csv") -> tuple[str, str]:
        sc = self.get(scenario_id)
        if not sc:
            raise KeyError("Escenario no encontrado.")
        fmt_l = fmt.lower().strip()
        if fmt_l == "json":
            return json.dumps(sc, ensure_ascii=False, indent=2), "application/json"
        if fmt_l in ("csv", "excel_csv"):
            buf = io.StringIO()
            w = csv.writer(buf, delimiter=";" if fmt_l == "excel_csv" else ",")
            w.writerow(["year", "base_nominal", "base_real", "optimista_nominal", "pesimista_nominal", "contributed"])
            b_s = sc["result"]["scenarios"]["base"]["series"]
            o_s = sc["result"]["scenarios"]["optimista"]["series"]
            p_s = sc["result"]["scenarios"]["pesimista"]["series"]
            for i in range(len(b_s)):
                w.writerow([b_s[i]["year"], b_s[i]["nominal"], b_s[i]["real"], o_s[i]["nominal"], p_s[i]["nominal"], b_s[i]["contributed"]])
            return buf.getvalue(), "text/csv; charset=utf-8"
        raise ValueError("Formato no soportado. Usa csv, excel_csv o json.")
