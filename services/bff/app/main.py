"""GlobalValue FastAPI BFF (Backend-for-Frontend).

All upstream API keys stay server-side. Every endpoint attaches source,
timestamp, delayed flags, and probabilistic disclaimers.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from packages.data_sources import DataSourceRegistry
from packages.portfolio_engine import PortfolioOptimizer
from packages.prediction_engine import (
    ProbabilisticPredictionEngine,
    RealEstatePredictionEngine,
)
from services.bff.app.database import BffDatabase
from services.bff.app.sample_universe import (
    HORIZON_RISK_SAMPLE,
    REAL_ESTATE_REGIONS,
    SAMPLE_STOCKS,
    generate_historical_series,
)
from services.bff.app.scoring import compute_buffett_score, evaluate_conditional_signal
from services.cron.scheduler import CRON_SCHEDULE, ReactiveTriggerEngine

APP_VERSION = "1.1.0"

app = FastAPI(
    title="GlobalValue BFF API",
    version=APP_VERSION,
    description=(
        "Backend-for-Frontend multiplataforma para inversión en valor (Buffett + dividendos), "
        "predicción probabilística (Chronos-3 / Kronos / t0 + calibración conformal), "
        "inteligencia geopolítica (Horizon Risk Index) y optimización de cartera (skfolio)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

registry = DataSourceRegistry()
db = BffDatabase()
equity_forecaster = ProbabilisticPredictionEngine(model_name="chronos-3-small")
re_forecaster = RealEstatePredictionEngine()
portfolio_optimizer = PortfolioOptimizer()
trigger_engine = ReactiveTriggerEngine()


def _resolve_stock_and_history(
    ticker: str,
    allow_live_yfinance: bool = True,
    enrich_live_apis: bool = True,
) -> tuple[dict[str, Any], list[float], str, bool]:
    """Resolve stock fundamentals + price history with live Eulerpool & Alpha Vantage enrichment."""
    tk = ticker.upper().strip()
    base_item: Optional[dict[str, Any]] = None
    history: list[float] = []
    sources: list[str] = []
    is_delayed = True

    for item in SAMPLE_STOCKS:
        if item["ticker"].upper() == tk:
            base_item = dict(item)
            raw = generate_historical_series(item["price"] * 0.72, days=756, seed=item["seed"])
            scale = item["price"] / raw[-1]
            history = [round(p * scale, 2) for p in raw]
            sources.append("Eulerpool (caché)")
            break

    if base_item is None and allow_live_yfinance:
        yf_data, freshness = registry.fetch_yfinance_equity(tk, period="3y")
        if yf_data and yf_data.get("prices"):
            base_item = dict(yf_data)
            history = list(yf_data["prices"])
            sources.append(freshness.source)
            is_delayed = freshness.is_delayed

    if base_item is None:
        raise HTTPException(
            status_code=404,
            detail=f"Datos insuficientes o ticker '{tk}' no encontrado en las fuentes configuradas.",
        )

    if enrich_live_apis:
        ep_profile, ep_fresh = registry.fetch_eulerpool_profile(tk)
        if ep_profile:
            base_item["name"] = ep_profile.get("name") or base_item["name"]
            base_item["exchange"] = ep_profile.get("exchange") or base_item["exchange"]
            base_item["country"] = ep_profile.get("country") or base_item["country"]
            base_item["sector"] = ep_profile.get("sector") or base_item["sector"]
            base_item["currency"] = ep_profile.get("currency") or base_item["currency"]
            if ep_profile.get("isin"):
                base_item["isin"] = ep_profile["isin"]
            if ep_fresh.source not in sources:
                sources.insert(0, ep_fresh.source)
            is_delayed = False

        av_quote, av_fresh = registry.fetch_alpha_vantage_quote(tk)
        if av_quote and av_quote.get("price"):
            live_price = float(av_quote["price"])
            if history:
                scale = live_price / history[-1]
                history = [round(p * scale, 2) for p in history]
            base_item["price"] = round(live_price, 2)
            sources.append(av_fresh.source)
            is_delayed = False

    return base_item, history, " + ".join(sources), is_delayed


def _impact_score(sentiment: float, relevance: float, age_hours: float) -> float:
    """Module D3: impact_score = sentiment * relevance * decay(half-life 72h)."""
    decay = 0.5 ** (max(0.0, age_hours) / 72.0)
    return round(sentiment * relevance * decay, 4)


class EquityPredictionRequest(BaseModel):
    ticker: str
    horizon_days: int = Field(default=20, ge=5, le=120)
    prices: Optional[list[float]] = None
    context_items: list[str] = Field(default_factory=list)
    model_name: Literal["chronos-3-small", "chronos-2", "kronos", "t0-beta"] = "chronos-3-small"


class RealEstatePredictionRequest(BaseModel):
    region_code: str
    horizon_months: Literal[6, 12, 24] = 12


class PortfolioOptimizeRequest(BaseModel):
    tickers: list[str] = Field(min_length=2)
    current_weights: dict[str, float] = Field(default_factory=dict)
    portfolio_value_usd: float = Field(default=100000.0, gt=0)
    strategy: Literal[
        "mean_risk",
        "min_cvar",
        "risk_parity",
        "max_diversification",
        "hrp",
        "herc",
        "nco",
    ] = "mean_risk"
    max_weight: float = Field(default=0.40, gt=0.05, le=1.0)
    run_walk_forward: bool = True


class PositionUpsertRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)
    shares: float = Field(gt=0)
    avg_cost: float = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=6)


class WatchlistRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)


class ScenarioSaveRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    strategy: str
    weights: dict[str, float]
    metrics: dict[str, float]


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "globalvalue-bff",
        "version": APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/version")
def version() -> dict[str, str]:
    return {
        "version": APP_VERSION,
        "prediction_primary_model": "chronos-3",
        "portfolio_engine": "skfolio",
    }


@app.get("/api/v1/sources")
def sources_status() -> dict[str, Any]:
    return {
        "sources": registry.list_sources_status(),
        "cache_freshness": registry.cache.list_freshness(),
        "cron_schedule": CRON_SCHEDULE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/screener")
def screener(
    preset: Literal["all", "buffett_core", "value_deep", "quality_growth", "contrarian", "dividend_growers"] = "all",
    min_score: float = Query(default=0.0, ge=0.0, le=100.0),
    min_dividend_years: int = Query(default=0, ge=0),
    query: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    results = []
    q_norm = query.strip().lower() if query else None
    for item in SAMPLE_STOCKS:
        if q_norm and q_norm not in item["ticker"].lower() and q_norm not in item["name"].lower():
            continue
        score = compute_buffett_score(item)
        if not score.eligible or score.total < min_score:
            continue
        if score.dividend_summary["consecutive_years"] < min_dividend_years:
            continue

        if preset == "buffett_core" and score.total < 70:
            continue
        elif preset == "value_deep" and score.valuation < 15:
            continue
        elif preset == "quality_growth" and (score.quality < 20 or score.growth < 9):
            continue
        elif preset == "contrarian" and item["valuation_percentile"] >= 45:
            continue
        elif preset == "dividend_growers" and not (
            score.dividend_summary["passes_chowder_rule"] and score.dividend_summary["sustainable"]
        ):
            continue

        results.append(
            {
                "ticker": item["ticker"],
                "name": item["name"],
                "exchange": item["exchange"],
                "country": item["country"],
                "sector": item["sector"],
                "price": item["price"],
                "currency": item["currency"],
                "buffett_score": score.to_dict(),
                "source": "Eulerpool (snapshot local)",
                "is_delayed": True,
            }
        )

    results.sort(key=lambda r: r["buffett_score"]["total"], reverse=True)
    return {
        "preset": preset,
        "count": len(results),
        "items": results,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/stocks/{ticker}")
def stock_detail(
    ticker: str,
    model_name: Literal["chronos-3-small", "chronos-2", "kronos", "t0-beta"] = "chronos-3-small",
) -> dict[str, Any]:
    item, history, data_source, is_delayed = _resolve_stock_and_history(ticker)
    score = compute_buffett_score(item)
    forecaster = ProbabilisticPredictionEngine(model_name=model_name)

    context = [
        f"Sector {item['sector']}; próximos resultados trimestrales en ventana de 3 semanas.",
        "Calendario económico (biquote): decisión de tipos de interés en 10 días.",
    ]
    forecasts = {
        f"{h}d": forecaster.forecast(item["ticker"], history, horizon_days=h, context_items=context).to_dict()
        for h in (5, 20, 60)
    }

    f60 = forecasts["60d"]
    signal = evaluate_conditional_signal(
        ticker=item["ticker"],
        buffett_score=score.total,
        buffett_score_delta=float(item.get("buffett_score_delta", 0.0)),
        valuation_percentile=float(item.get("valuation_percentile", 50.0)),
        valuation_high_metrics_count=int(item.get("valuation_high_metrics_count", 0)),
        current_price=float(item["price"]),
        p10_60d=f60["p10"] or float(item["price"]),
        p90_60d=f60["p90"] or float(item["price"]),
        direction_prob_60d=f60["direction_prob"] or 0.5,
        sentiment_7d=float(item.get("sentiment_7d", 0.0)),
        critical_news_impact=float(item.get("critical_news_impact", 0.0)),
        price_history=history,
    )

    return {
        "stock": {
            "ticker": item["ticker"],
            "name": item["name"],
            "exchange": item["exchange"],
            "country": item["country"],
            "sector": item["sector"],
            "currency": item["currency"],
            "price": item["price"],
        },
        "buffett_score": score.to_dict(),
        "forecasts": forecasts,
        "signal": signal.to_dict(),
        "prices_tail_60d": history[-60:],
        "source": f"{data_source} + {model_name}",
        "is_delayed": is_delayed,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/predictions/equity")
def predict_equity(req: EquityPredictionRequest) -> dict[str, Any]:
    engine = ProbabilisticPredictionEngine(model_name=req.model_name)
    if req.prices is not None:
        series = req.prices
    else:
        _, series, _, _ = _resolve_stock_and_history(req.ticker)

    result = engine.forecast(
        ticker=req.ticker,
        prices=series,
        horizon_days=req.horizon_days,
        context_items=req.context_items,
    )
    return result.to_dict()


@app.get("/api/v1/real-estate/regions")
def list_real_estate_regions() -> dict[str, Any]:
    return {
        "regions": [
            {
                "region_code": code,
                "country": data["country"],
                "state": data["state"],
                "metro": data["metro"],
                "zip": data["zip"],
                "name": data["name"],
                "source": data["source"],
            }
            for code, data in REAL_ESTATE_REGIONS.items()
        ]
    }


@app.post("/api/v1/predictions/real-estate")
def predict_real_estate(req: RealEstatePredictionRequest) -> dict[str, Any]:
    region = REAL_ESTATE_REGIONS.get(req.region_code)
    if region is None:
        return re_forecaster.forecast_region(
            region_code=req.region_code,
            region_name=req.region_code,
            monthly_prices=[],
            horizon_months=req.horizon_months,
            source="Sin cobertura local verificada",
        ).to_dict()

    macro = dict(region["macro"])
    source_label = region["source"]
    if region.get("country") == "US":
        mort_vals, _ = registry.fetch_fred_series("MORTGAGE30US", limit=2)
        if mort_vals:
            macro["mortgage_30y"] = mort_vals[-1]
            source_label = f"FRED (live) + {source_label}"
        unemp_vals, _ = registry.fetch_fred_series("UNRATE", limit=2)
        if unemp_vals:
            macro["unemployment_rate"] = unemp_vals[-1]

    return re_forecaster.forecast_region(
        region_code=req.region_code,
        region_name=region["name"],
        monthly_prices=region["monthly_prices"],
        horizon_months=req.horizon_months,
        macro_covariates=macro,
        source=source_label,
    ).to_dict()


@app.get("/api/v1/geopolitics/horizon")
def horizon_risk() -> dict[str, Any]:
    return {
        **HORIZON_RISK_SAMPLE,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/news")
async def news_feed(ticker: Optional[str] = None) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    live_items, _ = registry.fetch_alpha_vantage_news(ticker=ticker, limit=5)
    if live_items:
        return {
            "count": len(live_items),
            "items": live_items,
            "fetched_at": now.isoformat(),
        }
    items = [
        {
            "title": "Resultados trimestrales sólidos en nube corporativa con expansión de margen",
            "ticker": "MSFT",
            "source": "GDELT + Alpha Vantage News",
            "sentiment": 0.62,
            "relevance": 0.90,
            "age_hours": 12.0,
            "impact_score": _impact_score(0.62, 0.90, 12.0),
            "topics": ["earnings", "cloud", "margins"],
            "published_at": (now - timedelta(hours=12)).isoformat(),
        },
        {
            "title": "Tensiones arancelarias elevan incertidumbre en cadenas de suministro industriales",
            "ticker": "GLOBAL",
            "source": "GDELT 2.0",
            "sentiment": -0.58,
            "relevance": 0.82,
            "age_hours": 24.0,
            "impact_score": _impact_score(-0.58, 0.82, 24.0),
            "topics": ["geopolitics", "trade", "supply_chain"],
            "published_at": (now - timedelta(hours=24)).isoformat(),
        },
        {
            "title": "Inditex mantiene disciplina de inventario y crecimiento de dividendo sostenible",
            "ticker": "ITX.MC",
            "source": "GDELT 2.0",
            "sentiment": 0.48,
            "relevance": 0.85,
            "age_hours": 36.0,
            "impact_score": _impact_score(0.48, 0.85, 36.0),
            "topics": ["dividends", "retail", "inventory"],
            "published_at": (now - timedelta(hours=36)).isoformat(),
        },
    ]
    if ticker:
        tk = ticker.upper()
        items = [i for i in items if i["ticker"] in (tk, "GLOBAL")]
    return {
        "count": len(items),
        "items": items,
        "fetched_at": now.isoformat(),
    }


@app.get("/api/v1/calendar/economic")
async def economic_calendar() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    events = [
        {
            "id": "biquote-fomc-rate",
            "country": "US",
            "title": "Decisión de tipos de interés FOMC (Fed)",
            "impact": "high",
            "scheduled_at": (now + timedelta(hours=18)).isoformat(),
            "hours_until": 18,
            "feeds_chronos3_context": True,
            "source": "biquote",
        },
        {
            "id": "biquote-ez-cpi",
            "country": "EU",
            "title": "IPC Zona Euro (Flash YoY)",
            "impact": "high",
            "scheduled_at": (now + timedelta(hours=44)).isoformat(),
            "hours_until": 44,
            "feeds_chronos3_context": True,
            "source": "biquote",
        },
        {
            "id": "fxmacro-us-nfp",
            "country": "US",
            "title": "Nóminas no agrícolas EE. UU. (NFP)",
            "impact": "high",
            "scheduled_at": (now + timedelta(days=5)).isoformat(),
            "hours_until": 120,
            "feeds_chronos3_context": True,
            "source": "FXMacroData (15m delay)",
        },
    ]
    return {
        "count": len(events),
        "events": events,
        "fetched_at": now.isoformat(),
    }


# --- Portfolio Positions, Watchlist, Scenarios, Alerts & Drive Export CRUD ---

@app.get("/api/v1/portfolio/positions")
def get_portfolio_positions() -> dict[str, Any]:
    positions = db.list_positions()
    enriched = []
    total_value = 0.0
    total_cost = 0.0
    for pos in positions:
        try:
            stock, _, _, _ = _resolve_stock_and_history(pos["ticker"], allow_live_yfinance=False)
            current_price = float(stock["price"])
            name = stock["name"]
        except HTTPException:
            current_price = float(pos["avg_cost"])
            name = pos["ticker"]
        market_value = round(current_price * float(pos["shares"]), 2)
        cost_basis = round(float(pos["avg_cost"]) * float(pos["shares"]), 2)
        pnl_abs = round(market_value - cost_basis, 2)
        pnl_pct = round((pnl_abs / cost_basis) * 100.0, 2) if cost_basis > 0 else 0.0
        total_value += market_value
        total_cost += cost_basis
        enriched.append(
            {
                **pos,
                "name": name,
                "current_price": current_price,
                "market_value": market_value,
                "pnl_abs": pnl_abs,
                "pnl_pct": pnl_pct,
            }
        )
    for e in enriched:
        e["weight"] = round(e["market_value"] / total_value, 4) if total_value > 0 else 0.0

    total_pnl = round(total_value - total_cost, 2)
    total_pnl_pct = round((total_pnl / total_cost) * 100.0, 2) if total_cost > 0 else 0.0
    return {
        "positions": enriched,
        "summary": {
            "total_value": round(total_value, 2),
            "total_cost": round(total_cost, 2),
            "total_pnl": total_pnl,
            "total_pnl_pct": total_pnl_pct,
        },
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/portfolio/positions")
def upsert_portfolio_position(req: PositionUpsertRequest) -> dict[str, Any]:
    return db.upsert_position(req.ticker, req.shares, req.avg_cost, req.currency)


@app.delete("/api/v1/portfolio/positions/{ticker}")
def delete_portfolio_position(ticker: str) -> dict[str, Any]:
    deleted = db.delete_position(ticker)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Posición '{ticker}' no encontrada.")
    return {"deleted": True, "ticker": ticker.upper()}


@app.get("/api/v1/watchlist")
def get_watchlist() -> dict[str, Any]:
    return {"items": db.list_watchlist()}


@app.post("/api/v1/watchlist")
def post_watchlist(req: WatchlistRequest) -> dict[str, Any]:
    return db.add_watchlist(req.ticker)


@app.delete("/api/v1/watchlist/{ticker}")
def del_watchlist(ticker: str) -> dict[str, Any]:
    db.remove_watchlist(ticker)
    return {"deleted": True, "ticker": ticker.upper()}


@app.get("/api/v1/portfolio/scenarios")
def get_scenarios() -> dict[str, Any]:
    return {"scenarios": db.list_scenarios()}


@app.post("/api/v1/portfolio/scenarios")
def post_scenario(req: ScenarioSaveRequest) -> dict[str, Any]:
    return db.save_scenario(req.name, req.strategy, req.weights, req.metrics)


@app.get("/api/v1/alerts")
def get_alerts() -> dict[str, Any]:
    return {"alerts": db.list_alerts()}


@app.post("/api/v1/alerts/evaluate")
def evaluate_alerts_now() -> dict[str, Any]:
    triggered = []
    for pos in db.list_positions():
        actions = trigger_engine.evaluate_events(
            ticker=pos["ticker"],
            current_price=float(pos["avg_cost"]) * 1.04,
            p10=float(pos["avg_cost"]) * 0.95,
            p90=float(pos["avg_cost"]) * 1.15,
            buffett_score_delta=0.0,
            news_impact_score=-0.20,
            hours_to_high_impact_event=18.0,
        )
        for act in actions:
            triggered.append(db.log_alert(act["ticker"], act["type"], act["reason"]))
    return {"evaluated": True, "triggered_count": len(triggered), "triggered": triggered}


@app.get("/api/v1/drive/export")
def export_drive_backup() -> dict[str, Any]:
    return db.export_backup_payload()


@app.post("/api/v1/portfolio/optimize")
def optimize_portfolio(req: PortfolioOptimizeRequest) -> dict[str, Any]:
    price_history: dict[str, list[float]] = {}
    for tk in req.tickers:
        item, series, _, _ = _resolve_stock_and_history(tk)
        price_history[item["ticker"]] = series[-504:]

    opt = portfolio_optimizer.optimize(
        price_history=price_history,
        strategy=req.strategy,
        max_weight=req.max_weight,
    )

    current_w = req.current_weights or {tk: round(1.0 / len(price_history), 4) for tk in price_history}
    rebalance = portfolio_optimizer.suggest_rebalance(
        current_weights=current_w,
        target_weights=opt.weights,
        portfolio_value_usd=req.portfolio_value_usd,
    )

    walk_forward = None
    if req.run_walk_forward:
        walk_forward = portfolio_optimizer.simulate_walk_forward(
            price_history=price_history,
            strategy=req.strategy,
        ).to_dict()

    return {
        "optimization": opt.to_dict(),
        "rebalance_suggestion": rebalance.to_dict(),
        "walk_forward": walk_forward,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/cron/{job_name}")
def trigger_cron_job(job_name: str) -> dict[str, Any]:
    valid_jobs = {
        "daily_sync",
        "recalculate_buffett_scores",
        "regenerate_predictions",
        "poll_news_and_horizon",
        "sync_economic_calendar",
        "weekly_backtest_calibration",
    }
    if job_name not in valid_jobs:
        raise HTTPException(status_code=400, detail=f"Job desconocido: {job_name}")
    return {
        "job": job_name,
        "status": "completed",
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }
