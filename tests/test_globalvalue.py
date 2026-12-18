"""End-to-end test suite for GlobalValue engines, BFF API, and Section 0 invariants."""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from packages.data_sources.registry import compute_simhash
from packages.portfolio_engine.optimizer import PortfolioOptimizer, unpack_cpcv_splits
from packages.prediction_engine.engine import (
    ProbabilisticPredictionEngine,
    RealEstatePredictionEngine,
    assert_probabilistic_language,
)
from services.bff.app.main import app
from services.bff.app.sample_universe import generate_historical_series
from services.bff.app.scoring import compute_buffett_score, evaluate_conditional_signal
from services.cron.scheduler import ReactiveTriggerEngine

client = TestClient(app)


def test_section0_forbids_deterministic_language() -> None:
    assert_probabilistic_language("Escenario de compra con probabilidad histórica del 64%.")
    with pytest.raises(ValueError):
        assert_probabilistic_language("Precio objetivo de 500 USD garantizado")
    with pytest.raises(ValueError):
        assert_probabilistic_language("Esta acción va a subir mañana")
    with pytest.raises(ValueError):
        assert_probabilistic_language("Vender ahora sin dudar")


def test_prediction_engine_insufficient_data_never_fabricates() -> None:
    engine = ProbabilisticPredictionEngine()
    res = engine.forecast("TEST", [100.0, 101.0, 102.0], horizon_days=20)
    assert res.status == "insufficient_data"
    assert res.p10 is None and res.p50 is None and res.p90 is None
    assert "Datos insuficientes" in (res.reason or "")


def test_prediction_engine_quantiles_backtest_and_context() -> None:
    engine = ProbabilisticPredictionEngine(model_name="chronos-3-small")
    prices = generate_historical_series(100.0, days=756, seed=11)
    res = engine.forecast(
        "MSFT",
        prices,
        horizon_days=20,
        context_items=["Resultados trimestrales el jueves; decisión FOMC en 10 días."],
    )
    assert res.status == "ok"
    assert res.p10 is not None and res.p50 is not None and res.p90 is not None
    assert res.p10 <= res.p50 <= res.p90
    assert 0.0 <= (res.direction_prob or -1) <= 1.0
    assert (res.volatility or 0) > 0
    assert (res.max_drawdown_scenario or 1) <= 0
    assert res.backtest is not None
    assert res.backtest.sample_count > 0
    assert 0.0 <= res.backtest.interval_coverage <= 1.0
    assert "no garantía" in res.disclaimer.lower()


def test_real_estate_probabilistic_and_insufficient_data() -> None:
    re_engine = RealEstatePredictionEngine()
    ok = re_engine.forecast_region(
        "US-TX-AUSTIN-78701",
        "Austin 78701",
        [450000 + i * 2000 for i in range(36)],
        horizon_months=12,
    )
    assert ok.status == "ok"
    assert ok.p10 < ok.p50 < ok.p90
    assert len(ok.shap_drivers) == 4

    insuff = re_engine.forecast_region("ES-MD-MADRID", "Madrid", [], horizon_months=12)
    assert insuff.status == "insufficient_data"
    assert insuff.p50 is None


def test_buffett_scoring_and_dividend_growers() -> None:
    eligible = compute_buffett_score(
        {
            "market_cap_usd_m": 150000,
            "avg_daily_volume": 2000000,
            "price": 80.0,
            "pe_ratio": 16.0,
            "fcf_yield_pct": 5.5,
            "ev_ebitda": 11.0,
            "roe_pct": 25.0,
            "roic_pct": 19.0,
            "debt_to_equity": 0.35,
            "operating_margin_pct": 24.0,
            "revenue_cagr_5y_pct": 10.0,
            "eps_cagr_5y_pct": 12.0,
            "dividend_consecutive_years": 15,
            "dividend_yield_pct": 3.0,
            "payout_ratio_pct": 42.0,
            "dps_growth_5y_pct": 10.5,
            "fcf_dividend_coverage": 2.1,
            "moat_tags": [{"tag": "brand", "confidence": 0.9}, {"tag": "switching_cost", "confidence": 0.8}],
        }
    )
    assert eligible.eligible is True
    assert eligible.total >= 75.0
    assert eligible.dividend_summary["passes_chowder_rule"] is True
    assert eligible.dividend_summary["sustainable"] is True

    penny = compute_buffett_score({"market_cap_usd_m": 20, "avg_daily_volume": 50000, "price": 0.5, "is_otc": True})
    assert penny.eligible is False


def test_conditional_signal_explainability_and_hit_rate() -> None:
    prices = generate_historical_series(100.0, days=504, seed=42)
    sig = evaluate_conditional_signal(
        ticker="V",
        buffett_score=84.0,
        buffett_score_delta=2.0,
        valuation_percentile=32.0,
        valuation_high_metrics_count=0,
        current_price=300.0,
        p10_60d=290.0,
        p90_60d=345.0,
        direction_prob_60d=0.64,
        sentiment_7d=0.25,
        critical_news_impact=-0.10,
        price_history=prices,
    )
    assert sig.signal_type == "ESCENARIO_COMPRA"
    assert 0.0 <= sig.historical_hit_rate <= 1.0
    assert len(sig.conditions) == 10


def test_portfolio_optimizer_cpcv_and_rebalance() -> None:
    opt = PortfolioOptimizer()
    histories = {
        "MSFT": generate_historical_series(300.0, days=260, seed=1),
        "JNJ": generate_historical_series(150.0, days=260, seed=2),
        "V": generate_historical_series(250.0, days=260, seed=3),
    }
    for strat in ("mean_risk", "min_cvar", "risk_parity", "max_diversification", "hrp"):
        res = opt.optimize(histories, strategy=strat, max_weight=0.50)
        assert abs(sum(res.weights.values()) - 1.0) < 0.01
        assert res.advisory_only is True
        assert len(res.efficient_frontier) == 8

    reb = opt.suggest_rebalance({"MSFT": 0.5, "JNJ": 0.3, "V": 0.2}, {"MSFT": 0.3, "JNJ": 0.3, "V": 0.4}, 100000.0)
    assert reb.advisory_only is True
    assert reb.total_turnover > 0

    wf = opt.simulate_walk_forward(histories, strategy="risk_parity")
    assert wf.folds_evaluated >= 1

    # Verify CombinatorialPurgedCV list-of-folds unpacking
    fake_cpcv = [(np.array([0, 1, 2]), [np.array([3, 4]), np.array([5, 6])])]
    unpacked = unpack_cpcv_splits(fake_cpcv)
    assert unpacked[0][1].tolist() == [3, 4, 5, 6]


def test_reactive_triggers_and_simhash() -> None:
    assert compute_simhash("Apple reports earnings beat") == compute_simhash("Apple reports earnings beat!")
    trig = ReactiveTriggerEngine(max_alerts_per_day_per_ticker=3)
    actions = trig.evaluate_events(
        ticker="MSFT",
        current_price=380.0,
        p10=390.0,
        p90=460.0,
        buffett_score_delta=-12.0,
        news_impact_score=-0.82,
        hours_to_high_impact_event=12.0,
    )
    types = {a["type"] for a in actions}
    assert {"PUSH_IMMEDIATE", "SIGNAL_REVIEW", "WINDOW_NOTIFICATION", "RERUN_CHRONOS3_WITH_CONTEXT"} <= types
    # 4th push/alert for same ticker on same day should respect cooldown of 3/day/ticker
    more = trig.evaluate_events(
        ticker="MSFT",
        current_price=380.0,
        p10=390.0,
        p90=460.0,
        buffett_score_delta=-12.0,
        news_impact_score=-0.82,
    )
    assert more == []


def test_bff_api_endpoints() -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/version").json()["prediction_primary_model"] == "chronos-3"
    assert len(client.get("/api/v1/sources").json()["sources"]) >= 13

    scr = client.get("/api/v1/screener?preset=dividend_growers")
    assert scr.status_code == 200
    assert scr.json()["count"] >= 1

    detail = client.get("/api/v1/stocks/V")
    assert detail.status_code == 200
    body = detail.json()
    assert set(body["forecasts"].keys()) == {"5d", "20d", "60d"}
    assert "historical_hit_rate" in body["signal"]

    re_ok = client.post("/api/v1/predictions/real-estate", json={"region_code": "US-TX-AUSTIN-78701", "horizon_months": 12})
    assert re_ok.status_code == 200
    assert re_ok.json()["status"] == "ok"

    re_es = client.post("/api/v1/predictions/real-estate", json={"region_code": "ES-MD-MADRID", "horizon_months": 12})
    assert re_es.json()["status"] == "insufficient_data"

    assert client.get("/api/v1/geopolitics/horizon").json()["global_index"] > 0
    assert client.get("/api/v1/news").json()["count"] >= 1
    assert client.get("/api/v1/calendar/economic").json()["count"] >= 1

    opt_resp = client.post(
        "/api/v1/portfolio/optimize",
        json={"tickers": ["MSFT", "JNJ", "V"], "strategy": "hrp", "portfolio_value_usd": 50000},
    )
    assert opt_resp.status_code == 200
    assert opt_resp.json()["rebalance_suggestion"]["advisory_only"] is True

    assert client.post("/api/v1/cron/daily_sync").json()["status"] == "completed"

    # SQLite Portfolio Positions, Watchlist, Scenarios, Alerts & Drive Export CRUD
    pos_list = client.get("/api/v1/portfolio/positions")
    assert pos_list.status_code == 200
    assert len(pos_list.json()["positions"]) >= 1

    added = client.post("/api/v1/portfolio/positions", json={"ticker": "PG", "shares": 15, "avg_cost": 165.0, "currency": "USD"})
    assert added.status_code == 200
    assert client.delete("/api/v1/portfolio/positions/PG").json()["deleted"] is True

    assert client.post("/api/v1/watchlist", json={"ticker": "MSFT"}).json()["ticker"] == "MSFT"
    assert len(client.get("/api/v1/watchlist").json()["items"]) >= 1

    scen = client.post(
        "/api/v1/portfolio/scenarios",
        json={"name": "HRP 2026", "strategy": "hrp", "weights": {"V": 0.5, "MSFT": 0.5}, "metrics": {"sharpe_ratio": 0.8}},
    )
    assert scen.status_code == 200
    assert len(client.get("/api/v1/portfolio/scenarios").json()["scenarios"]) >= 1

    assert client.post("/api/v1/alerts/evaluate").json()["evaluated"] is True
    assert client.get("/api/v1/drive/export").json()["sha256"]



def test_phase2_security_headers_metrics_and_plain_errors() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("X-Request-ID")

    m = client.get("/metrics")
    assert m.status_code == 200
    assert m.json()["http"]["total_requests"] >= 1

    not_found = client.get("/api/v1/stocks/ZZZZ_NONEXISTENT_999")
    assert not_found.status_code == 404
    err = not_found.json()
    assert err["code"] == "HTTP_404"
    assert "action" in err and "request_id" in err


def test_phase3_search_views_automations_exports_ical_and_gdpr() -> None:
    # Global search
    sr = client.get("/api/v1/search?q=msft")
    assert sr.status_code == 200
    assert any(r["id"] == "MSFT" for r in sr.json()["results"])

    # Saved views
    sv = client.post("/api/v1/views", json={"name": "Top Calidad", "preset": "buffett_core", "min_score": 75, "min_dividend_years": 5})
    assert sv.status_code == 200
    assert len(client.get("/api/v1/views").json()["views"]) >= 1

    # Automation rules ("cuando pase X, haz Y")
    ar = client.post("/api/v1/automations", json={"name": "Alerta tensión", "trigger_metric": "horizon_risk", "operator": ">=", "threshold": 30.0, "action_type": "NOTIFICAR"})
    assert ar.status_code == 200
    ev = client.post("/api/v1/automations/evaluate")
    assert ev.status_code == 200
    assert len(ev.json()["matched"]) >= 1

    # Notes & Webhooks
    assert client.post("/api/v1/notes", json={"entity_id": "V", "content": "Revisar margen operativo"}).status_code == 200
    assert client.post("/api/v1/webhooks", json={"url": "https://example.org/hook", "events": ["SIGNAL_REVIEW"]}).status_code == 200

    # CSV export + bulk import with duplicate detection
    csv_out = client.get("/api/v1/export/portfolio.csv")
    assert csv_out.status_code == 200
    assert "ticker,shares,avg_cost,currency" in csv_out.text
    imp = client.post("/api/v1/import/portfolio.csv", json={"csv_content": "ticker,shares,avg_cost,currency\nV,115,280.0,USD\n"})
    assert imp.status_code == 200
    assert imp.json()["imported"] == 1
    assert imp.json()["duplicates_updated"] == 1

    # Printable HTML/PDF report & iCal (.ics) export
    rep = client.get("/api/v1/export/report.html")
    assert rep.status_code == 200 and "Informe de Cartera" in rep.text
    ics = client.get("/api/v1/calendar/economic.ics")
    assert ics.status_code == 200 and "BEGIN:VCALENDAR" in ics.text

    # Activity log & GDPR Art. 17 erasure
    assert len(client.get("/api/v1/activity").json()["activity"]) >= 1
    erased = client.delete("/api/v1/gdpr/erase")
    assert erased.status_code == 200 and erased.json()["erased"] is True
    # Re-seed one position so subsequent tests/runs have clean state
    client.post("/api/v1/portfolio/positions", json={"ticker": "V", "shares": 110, "avg_cost": 278.5, "currency": "USD"})


def test_phase4_desktop_launcher_helpers() -> None:
    from services.bff.desktop_launcher import _find_free_port

    port = _find_free_port(18080)
    assert isinstance(port, int) and port > 1024


def test_bloque2_and_bloque4_gdpr_consent_user_guide_and_packaging() -> None:
    from pathlib import Path
    from services.bff.desktop_launcher import _configure_launcher_logger

    # GDPR consent persistence
    c1 = client.post("/api/v1/gdpr/consent", json={"accepted": True, "policy_version": "2.0.1"})
    assert c1.status_code == 200 and c1.json()["accepted"] is True
    c2 = client.get("/api/v1/gdpr/consent")
    assert c2.status_code == 200 and c2.json()["policy_version"] == "2.0.1"

    # Downloadable plain-language user guide
    guide = client.get("/api/v1/docs/user-guide.html")
    assert guide.status_code == 200 and "Guía de Usuario — GlobalValue" in guide.text

    # Structured desktop launcher logger & packaging files integrity
    log = _configure_launcher_logger()
    assert log is not None
    root = Path(__file__).resolve().parents[1]
    assert (root / "README.md").is_file()
    assert (root / "README-DISTRIBUCION.md").is_file()
    assert (root / "CHANGELOG.md").is_file()
    assert (root / "infra/packaging/windows/globalvalue.iss").is_file()
    assert (root / "infra/packaging/linux/globalvalue.desktop").is_file()
    assert (root / ".github/workflows/release-desktop.yml").is_file()


def test_mobile_android_and_ios_manifests() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    android_manifest = (root / "apps/mobile/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert "android.permission.INTERNET" in android_manifest
    assert 'android:label="GlobalValue"' in android_manifest

    ios_plist = (root / "apps/mobile/ios/Runner/Info.plist").read_text(encoding="utf-8")
    assert "<string>GlobalValue</string>" in ios_plist
    assert "NSFaceIDUsageDescription" in ios_plist
    assert "ITSAppUsesNonExemptEncryption" in ios_plist


def test_v211_version_scripts_and_os_guides() -> None:
    from pathlib import Path
    from services.bff.app.version import APP_VERSION, get_user_data_dir

    root = Path(__file__).resolve().parents[1]
    assert APP_VERSION == (root / "VERSION").read_text(encoding="utf-8").strip()
    assert get_user_data_dir().is_dir()

    for rel in (
        "scripts/build-macos.sh",
        "scripts/build-windows.ps1",
        "scripts/build-linux.sh",
        "scripts/build-android.sh",
        "scripts/build-ios.sh",
        "README-MACOS.md",
        "README-WINDOWS.md",
        "README-ANDROID.md",
        "README-IOS.md",
        "README-LINUX.md",
        "README-SOLUCION-PROBLEMAS.md",
    ):
        assert (root / rel).is_file(), f"Missing expected file: {rel}"

    gradle = (root / "apps/mobile/android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert 'create("release")' in gradle
    assert "isDebuggable = false" in gradle


def test_v212_windowed_none_stdio_guard() -> None:
    import sys
    from services.bff.desktop_launcher import _ensure_stdio

    orig_out, orig_err = sys.stdout, sys.stderr
    try:
        sys.stdout = None
        sys.stderr = None
        _ensure_stdio()
        assert sys.stdout is not None and sys.stderr is not None
    finally:
        sys.stdout, sys.stderr = orig_out, orig_err
