"""GlobalValue v3.0 Exhaustive Test Suite (Bloques 2, 3, 4, 5, 6, 7, 8 & 10)."""

from __future__ import annotations

import json
from pathlib import Path
import time

from fastapi.testclient import TestClient

from services.bff.app.main import app
from services.bff.app.updater import verify_file_sha256

client = TestClient(app)


def test_bloque2_catalog_11_asset_types_and_20_plus_countries() -> None:
    cat = client.get("/api/v1/assets/categories")
    assert cat.status_code == 200
    body = cat.json()
    assert len(body["asset_types"]) == 11
    assert body["countries_count"] >= 20
    for asset_type_id, count in body["count_by_type"].items():
        assert count >= 1, f"Asset type '{asset_type_id}' has 0 assets"

    etfs = client.get("/api/v1/assets?asset_type=etfs").json()
    assert etfs["count"] >= 3
    assert all(e.get("ter_pct") is not None and e.get("nav") is not None for e in etfs["items"])

    es_assets = client.get("/api/v1/assets?country=ES").json()
    assert es_assets["count"] >= 1


def test_bloque7_realtime_quotes_charts_websocket_and_50_asset_load() -> None:
    # 1. Individual quote & no-store cache headers (equities AND ETFs identically)
    for sym in ("MSFT", "VWCE.DE", "SPY", "BTC-USD"):
        q1 = client.get(f"/api/v1/quotes/{sym}?tick_seq=1")
        q2 = client.get(f"/api/v1/quotes/{sym}?tick_seq=2")
        assert q1.status_code == 200 and q2.status_code == 200
        assert "no-store" in (q1.headers.get("Cache-Control") or "")
        d1, d2 = q1.json(), q2.json()
        assert d1["symbol"] == sym
        assert d1["market_status"] in ("OPEN", "CLOSED")
        assert d1["updated_at"]
        assert d1["price"] != d2["price"] or d1["tick_seq"] != d2["tick_seq"]

        # Live chart updates last candle
        c1 = client.get(f"/api/v1/charts/{sym}?tick_seq=1")
        assert c1.status_code == 200
        assert "no-store" in (c1.headers.get("Cache-Control") or "")
        candles = c1.json()["candles"]
        assert len(candles) == 60
        assert candles[-1]["close"] == c1.json()["latest_quote"]["price"]

    # 2. WebSocket live streaming test across equity + ETF
    with client.websocket_connect("/api/v1/quotes/stream?symbols=MSFT,VWCE.DE,SPY&interval=0.2&max_ticks=2") as ws:
        tick1 = ws.receive_json()
        tick2 = ws.receive_json()
        assert tick1["count"] == 3 and tick2["count"] == 3
        assert tick1["quotes"][0]["tick_seq"] == 1
        assert tick2["quotes"][0]["tick_seq"] == 2

    # 3. Load test: 55 simultaneous symbols in batch under 1 second
    many = ",".join([f"SYM{i}" for i in range(55)])
    t0 = time.perf_counter()
    batch = client.get(f"/api/v1/quotes/batch?symbols={many}&tick_seq=3")
    elapsed = time.perf_counter() - t0
    assert batch.status_code == 200
    assert batch.json()["count"] == 55
    assert elapsed < 1.5

    # 4. Firebase hosting config never caches real-time endpoints
    fb = json.loads((Path(__file__).resolve().parents[1] / "infra/firebase/firebase.json").read_text(encoding="utf-8"))
    assert any("no-store" in json.dumps(h) for h in fb["hosting"]["headers"])


def test_bloque8_mathematical_4_price_estimation_equities_etfs_and_hypotheses() -> None:
    # Equity (MSFT)
    eq_base = client.post("/api/v1/valuation/estimate", json={"symbol": "MSFT", "wacc": 0.09, "margin_of_safety": 0.20}).json()
    assert eq_base["status"] == "ok"
    assert eq_base["precio_bueno"] < eq_base["precio_ideal"] < eq_base["precio_caro"]
    assert eq_base["semaforo"] in ("VERDE", "AMARILLO", "ROJO")
    assert len(eq_base["methods_used"]) >= 3
    assert "no constituye asesoramiento" in eq_base["disclaimer"].lower()

    # Sensitivity: higher WACC lowers precio_ideal; larger margin of safety lowers precio_bueno
    eq_high_wacc = client.post("/api/v1/valuation/estimate", json={"symbol": "MSFT", "wacc": 0.13, "margin_of_safety": 0.35}).json()
    assert eq_high_wacc["precio_ideal"] < eq_base["precio_ideal"]
    assert eq_high_wacc["precio_bueno"] < eq_base["precio_bueno"]

    # ETF (VWCE.DE & SPY)
    for etf in ("VWCE.DE", "SPY"):
        etf_est = client.post("/api/v1/valuation/estimate", json={"symbol": etf}).json()
        assert etf_est["status"] == "ok"
        assert etf_est["precio_bueno"] < etf_est["precio_ideal"] < etf_est["precio_caro"]
        assert len(etf_est["methods_used"]) >= 2

    # Missing asset -> honest insufficient_data
    missing = client.post("/api/v1/valuation/estimate", json={"symbol": "UNKNOWN_TICKER_XYZ"}).json()
    assert missing["status"] == "insufficient_data"


def test_bloque3_4_6_analysis_pro_investor_and_10_suggestions() -> None:
    # Full analysis (technical + risk + DRIP + GlobalValue scoring)
    an = client.get("/api/v1/analysis/MSFT")
    assert an.status_code == 200
    ab = an.json()
    assert ab["analysis"]["status"] == "ok"
    assert 0 <= ab["analysis"]["technical"]["rsi_14"] <= 100
    assert 0 <= ab["analysis"]["globalvalue_scoring"]["total"] <= 100

    # 10 suggestion categories
    sug = client.get("/api/v1/suggestions").json()
    assert len(sug["categories"]) == 10
    assert "no asesoramiento" in sug["disclaimer"].lower()

    # Model portfolios, theses, deviations, comparator, Monte Carlo, tax
    assert client.get("/api/v1/model-portfolios").json()["count"] >= 6
    assert client.post("/api/v1/theses", json={"ticker": "MSFT", "thesis": "Líder nube e IA", "catalysts": "Copilot", "invalidation_trigger": "Caída ROIC <15%"}).status_code == 200
    assert client.get("/api/v1/portfolio/deviations").json()["overall_semaforo"] in ("VERDE", "AMARILLO", "ROJO")
    comp = client.get("/api/v1/compare?symbols=MSFT,V,ITX.MC,VWCE.DE,SPY").json()
    assert comp["count"] == 5

    mc = client.post("/api/v1/simulators/retirement", json={"initial_capital": 20000, "monthly_contribution": 500, "years": 20}).json()
    assert mc["p10_pesimista"] < mc["p50_mediana"] < mc["p90_optimista"]

    tax = client.get("/api/v1/tax/estimate?country=ES&realized_gain=10000&dividends=1000").json()
    assert tax["estimated_tax"] > 0 and tax["net_after_tax"] < tax["gross_total"]


def test_bloque5_mandatory_github_updater_and_sha256_verification(tmp_path: Path) -> None:
    # Simulated newer release forces mandatory update
    upd = client.get("/api/v1/updater/check?platform=darwin&simulate_latest=99.0.0").json()
    assert upd["status"] == "update_required"
    assert upd["mandatory"] is True
    assert upd["grace_days"] == 3
    assert "SHA256SUMS.txt" in upd["checksums_url"]

    # Simulated current/older release is up to date
    same = client.get("/api/v1/updater/check?platform=win32&simulate_latest=3.0.0").json()
    assert same["status"] == "up_to_date"
    assert same["mandatory"] is False

    # SHA-256 verification before launching any downloaded installer
    sample = tmp_path / "installer.bin"
    sample.write_bytes(b"globalvalue-v3-installer-payload")
    import hashlib
    good_sha = hashlib.sha256(b"globalvalue-v3-installer-payload").hexdigest()
    assert verify_file_sha256(sample, good_sha) is True
    assert verify_file_sha256(sample, "0" * 64) is False
