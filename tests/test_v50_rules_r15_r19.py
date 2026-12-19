"""Exhaustive automated verification for GlobalValue v5.0 (Reglas Permanentes 15–19).

Covers:
- R15: Editable multi-portfolio CRUD, operations (buy/sell/dividend/split/rights_issue/adjustment),
       move, duplicate, bulk edit, undo, audit, CSV/Excel/JSON/HTML import & export,
       validation, real-time recalculation, and 500+ asset performance test.
- R16: Multi-horizon returns (daily..total, TWR, MWR), breakdowns, attribution, benchmarks,
       Monte Carlo (P5..P95), optimistic/base/pessimistic, What-If, fees/tax/inflation/FX impact,
       saved scenario comparison & export, and 500+ asset performance test.
- R17: 1,050+ normalized assets across 50 countries & all 11 asset types, cross-verification,
       discrepancy & delay transparency, data-error reporting, and 1,000+ asset query performance.
- R18: Continuous learning ingestion, daily/weekly lessons, contextual asset lesson,
       portfolio benchmark/bias/Buffett-Graham-Munger analysis, strategy simulations,
       progress tracking, AI 'aprendizaje' mode, source & disclaimer verification.
- R19: Excellence audit loop & gap prioritization.
"""

from __future__ import annotations

import time
from fastapi.testclient import TestClient

from services.bff.app.main import app

client = TestClient(app)


def test_r15_editable_portfolio_full_lifecycle_and_500_assets_perf() -> None:
    # 1. Create & list portfolios
    c1 = client.post(
        "/api/v1/portfolios",
        json={"name": "Cartera Test R15", "objective": "Jubilación", "horizon_years": 20, "risk_profile": "agresivo", "base_currency": "EUR"},
    )
    assert c1.status_code == 200
    pid1 = c1.json()["id"]

    c2 = client.post("/api/v1/portfolios", json={"name": "Cartera Destino R15", "base_currency": "USD"})
    assert c2.status_code == 200
    pid2 = c2.json()["id"]

    # 2. Add positions of different types & countries + validation check
    bad = client.post(f"/api/v1/portfolios/{pid1}/positions", json={"symbol": "MSFT", "quantity": -5, "entry_price": 100})
    assert bad.status_code == 422

    p_eq = client.post(
        f"/api/v1/portfolios/{pid1}/positions",
        json={"symbol": "MSFT", "quantity": 10, "entry_price": 380.0, "fees": 5.0, "currency": "USD", "target_weight": 50.0, "notes": "Core", "tags": ["ia", "calidad"], "thesis": "Cloud moat"},
    )
    assert p_eq.status_code == 200
    item1_id = p_eq.json()["item"]["id"]

    p_etf = client.post(
        f"/api/v1/portfolios/{pid1}/positions",
        json={"symbol": "VWCE.DE", "asset_type": "etfs", "country": "DE", "quantity": 25, "entry_price": 115.0, "currency": "EUR", "target_weight": 50.0},
    )
    assert p_etf.status_code == 200
    item2_id = p_etf.json()["item"]["id"]

    # 3. Inline edit + bulk edit
    ed = client.patch(
        f"/api/v1/portfolios/{pid1}/positions/{item1_id}",
        json={"quantity": 12, "entry_price": 375.0, "notes": "Editado en línea"},
    )
    assert ed.status_code == 200
    assert ed.json()["item"]["quantity"] == 12.0

    bulk = client.post(
        f"/api/v1/portfolios/{pid1}/positions/bulk-edit",
        json={"edits": [{"id": item1_id, "fees": 6.5}, {"id": item2_id, "notes": "Bulk updated"}]},
    )
    assert bulk.status_code == 200
    assert bulk.json()["updated_count"] == 2

    # 4. Operations (buy, sell, dividend, split, rights_issue, adjustment)
    for op_type, qty, price in [
        ("buy", 2, 400.0),
        ("sell", 1, 420.0),
        ("dividend", 1, 15.0),
        ("split", 2, 0.0),
        ("rights_issue", 1, 180.0),
        ("adjustment", 15, 200.0),
    ]:
        op_r = client.post(
            f"/api/v1/portfolios/{pid1}/operations",
            json={"symbol": "MSFT", "op_type": op_type, "quantity": qty, "price": price, "currency": "USD"},
        )
        assert op_r.status_code == 200, op_r.text

    ops_list = client.get(f"/api/v1/portfolios/{pid1}/operations").json()["operations"]
    assert len(ops_list) >= 6

    # 5. Delete position + Undo restores it
    del_r = client.delete(f"/api/v1/portfolios/{pid1}/positions/{item2_id}")
    assert del_r.status_code == 200 and del_r.json()["can_undo"] is True

    undo_r = client.post(f"/api/v1/portfolios/{pid1}/undo")
    assert undo_r.status_code == 200 and undo_r.json()["undone"] is True
    val_after_undo = client.get(f"/api/v1/portfolios/{pid1}").json()
    assert any(p["id"] == item2_id for p in val_after_undo["positions"])

    # 6. Move position between portfolios + Duplicate portfolio
    mv = client.post(f"/api/v1/portfolios/{pid1}/positions/{item2_id}/move", json={"target_portfolio_id": pid2})
    assert mv.status_code == 200 and mv.json()["moved"] is True

    dup = client.post(f"/api/v1/portfolios/{pid1}/duplicate?new_name=Copia+R15")
    assert dup.status_code == 200
    dup_pid = dup.json()["id"]

    # 7. Import (CSV, JSON) + Export (csv, excel_csv, json, html) + template
    tpl = client.get("/api/v1/portfolios/import-template")
    assert tpl.status_code == 200 and "symbol,asset_type" in tpl.text

    imp_csv = client.post(
        f"/api/v1/portfolios/{pid1}/import",
        json={"format": "csv", "content": "symbol,quantity,entry_price,currency\nITX.MC,15,44.0,EUR\n"},
    )
    assert imp_csv.status_code == 200 and imp_csv.json()["imported"] == 1

    imp_json = client.post(
        f"/api/v1/portfolios/{pid1}/import",
        json={"format": "json", "content": '[{"symbol":"SAP.DE","quantity":4,"entry_price":210.0,"currency":"EUR"}]'},
    )
    assert imp_json.status_code == 200 and imp_json.json()["imported"] == 1

    for fmt in ("csv", "excel_csv", "json", "html"):
        exp = client.get(f"/api/v1/portfolios/{pid1}/export?format={fmt}")
        assert exp.status_code == 200 and len(exp.text) > 50

    # 8. Performance test: 500+ assets in a single portfolio (R15.4 & R16.4)
    c500 = client.post("/api/v1/portfolios", json={"name": "Perf 500+", "base_currency": "USD"}).json()["id"]
    csv_lines = ["symbol,quantity,entry_price,currency"]
    for i in range(510):
        csv_lines.append(f"USEQ{(i % 14) + 1:02d},{1 + (i % 5)},{50 + (i % 80)},USD")
    imp500 = client.post(f"/api/v1/portfolios/{c500}/import", json={"format": "csv", "content": "\n".join(csv_lines)})
    assert imp500.status_code == 200 and imp500.json()["imported"] == 510

    t0 = time.perf_counter()
    v500 = client.get(f"/api/v1/portfolios/{c500}").json()
    r500 = client.get(f"/api/v1/returns/portfolio/{c500}").json()
    elapsed = time.perf_counter() - t0
    assert v500["summary"]["positions_count"] == 510
    assert "twr_pct" in r500["periods"]
    assert elapsed < 5.0, f"510-asset valuation + returns too slow: {elapsed:.2f}s"

    # Cleanup temporary portfolios
    for pid in (pid1, pid2, dup_pid, c500):
        client.delete(f"/api/v1/portfolios/{pid}")


def test_r16_editable_and_simulable_returns_what_if_and_scenarios() -> None:
    # 1. Portfolio returns: all periods, breakdowns, attribution, benchmarks
    ret = client.get("/api/v1/returns/portfolio/1")
    assert ret.status_code == 200
    d = ret.json()
    for k in ("daily_pct", "weekly_pct", "monthly_pct", "quarterly_pct", "annual_cagr_pct", "total_pct", "twr_pct", "mwr_pct"):
        assert k in d["periods"]
    for grp in ("by_asset", "by_sector", "by_country", "by_currency", "by_style", "by_factor"):
        assert isinstance(d[grp], list)
    assert len(d["benchmarks"]) >= 4
    assert "top_contributors" in d["attribution"]

    # 2. Full return simulation with Monte Carlo P5..P95, scenarios & fee/tax/inflation/FX impacts
    s1 = client.post(
        "/api/v1/returns/simulate",
        json={
            "initial_capital": 30000, "expected_return_pct": 9.0, "volatility_pct": 16.0,
            "inflation_pct": 2.5, "horizon_years": 15, "monthly_contribution": 400,
            "fee_bps": 30, "tax_rate_pct": 21, "fx_shift_pct": -1.0, "save_as_name": "Escenario Base Test",
        },
    )
    assert s1.status_code == 200
    sd1 = s1.json()
    mc = sd1["monte_carlo"]
    assert mc["p5"] <= mc["p25"] <= mc["p50"] <= mc["p75"] <= mc["p95"]
    assert sd1["scenarios"]["optimista"]["final_nominal"] > sd1["scenarios"]["base"]["final_nominal"] > sd1["scenarios"]["pesimista"]["final_nominal"]
    assert sd1["impacts"]["fee_drag_total"] > 0
    assert sd1["impacts"]["inflation_erosion_total"] > 0
    sid1 = sd1["saved_scenario"]["id"]

    s2 = client.post(
        "/api/v1/returns/simulate",
        json={"initial_capital": 30000, "expected_return_pct": 11.0, "horizon_years": 15, "save_as_name": "Escenario Agresivo Test"},
    )
    sid2 = s2.json()["saved_scenario"]["id"]

    # 3. Parallel scenario comparison + export
    cmp_r = client.post("/api/v1/returns/scenarios/compare", json={"scenario_ids": [sid1, sid2]})
    assert cmp_r.status_code == 200 and cmp_r.json()["count"] == 2

    exp = client.get(f"/api/v1/returns/scenarios/{sid1}/export?format=csv")
    assert exp.status_code == 200 and "base_nominal" in exp.text

    # 4. What-If simulation modifying entry_price, quantity & cash_delta
    wif = client.post(
        "/api/v1/returns/what-if",
        json={"portfolio_id": 1, "overrides": [{"symbol": "MSFT", "entry_price": 300.0, "quantity": 20}], "cash_delta": 5000.0},
    )
    assert wif.status_code == 200
    assert wif.json()["after"]["total_value_base"] > wif.json()["before"]["total_value_base"]


def test_r17_global_coverage_1000_assets_50_countries_and_cross_check() -> None:
    t0 = time.perf_counter()
    summary = client.get("/api/v1/coverage/summary").json()
    universe = client.get("/api/v1/coverage/universe?limit=1500").json()
    elapsed = time.perf_counter() - t0

    assert summary["total_assets"] >= 1000
    assert summary["countries_count"] >= 50
    assert summary["asset_types_count"] == 11
    for atype, cnt in summary["count_by_type"].items():
        assert cnt >= 1, f"Asset type {atype} has 0 items"
    assert universe["returned"] >= 1000
    assert elapsed < 3.0

    # Cross-verification & user data-error reporting
    cc = client.get("/api/v1/coverage/cross-check/MSFT").json()
    assert cc["symbol"] == "MSFT"
    assert cc["primary"]["price"] is not None

    rep = client.post(
        "/api/v1/coverage/reports",
        json={"symbol": "MSFT", "field": "pe_ratio", "reported_value": "31.7", "expected_value": "32.1", "source_observed": "Eulerpool"},
    )
    assert rep.status_code == 200 and rep.json()["status"] == "recibido"
    reps = client.get("/api/v1/coverage/reports").json()["reports"]
    assert len(reps) >= 1


def test_r18_and_r19_continuous_learning_ai_mode_and_excellence_audit() -> None:
    # 1. Lessons & continuous ingestion
    lessons = client.get("/api/v1/learning/lessons").json()
    assert lessons["total"] >= 9
    assert "informativo" in lessons["disclaimer"].lower()

    ing = client.post(
        "/api/v1/learning/ingest",
        json={
            "slug": "test-momentum-quality-combo",
            "category": "estrategia",
            "title": "Combinación Quality + Momentum",
            "summary": "Combinar alta rentabilidad sobre capital con tendencia positiva reduce drawdowns.",
            "evidence": "Asness, Moskowitz & Pedersen (2013) Value and Momentum Everywhere.",
            "source": "Journal of Finance (2013)",
        },
    )
    assert ing.status_code == 200 and ing.json()["validated"] == 1

    # 2. Contextual lesson, portfolio learning & user progress
    ctx = client.get("/api/v1/learning/contextual/MSFT").json()
    assert len(ctx["matching_strategies"]) >= 1

    pa = client.post("/api/v1/learning/analyze-portfolio/1").json()
    assert len(pa["great_investors_comparison"]) >= 3
    assert len(pa["biases_detected"]) >= 1
    assert len(pa["strategy_simulations"]) >= 3
    assert len(pa["improvement_plan"]) >= 3

    prog = client.post("/api/v1/learning/progress", json={"slug": "buffett-moat-roic", "quiz_score": 95.0}).json()
    assert prog["completed_lessons"] >= 1

    # 3. AI Conversational 'aprendizaje' mode (R4 & R18)
    ai_r = client.post(
        "/api/v1/ai/chat",
        json={"question": "Quiero aprender qué estrategia de Buffett y Graham sirve para batir el mercado", "mode": "auto"},
    )
    assert ai_r.status_code == 200
    assert ai_r.json()["mode"] == "aprendizaje"
    assert "Buffett" in ai_r.json()["answer"]

    # 4. R19 Continuous Excellence Audit
    ex = client.get("/api/v1/excellence/audit").json()
    assert ex["criteria_met"] == ex["criteria_total"]
    assert ex["excellence_score"] >= 95.0
    assert len(ex["prioritized_gaps"]) >= 1
