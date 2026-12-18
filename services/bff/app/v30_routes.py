"""GlobalValue v3.0 API Router (Bloques 2, 3, 4, 5, 6, 7 & 8)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from services.bff.app.catalog import (
    ASSET_TYPES,
    catalog_coverage_summary,
    find_catalog_asset,
    query_catalog,
)
from services.bff.app.database import BffDatabase
from services.bff.app.pro_investor import (
    MODEL_PORTFOLIOS,
    analyze_portfolio_deviations,
    compare_assets,
    estimate_country_tax,
    generate_suggestions,
    simulate_retirement_monte_carlo,
)
from services.bff.app.realtime import (
    build_batch_quotes,
    build_live_quote,
    build_realtime_chart,
)
from services.bff.app.sample_universe import generate_historical_series
from services.bff.app.updater import check_for_mandatory_update
from services.bff.app.valuation import (
    compute_technical_and_risk_analysis,
    estimate_asset_prices,
)

router = APIRouter()
_db = BffDatabase()


class ValuationEstimateRequest(BaseModel):
    symbol: str
    wacc: float = Field(default=0.09, ge=0.03, le=0.25)
    growth_g: Optional[float] = Field(default=None, ge=-0.05, le=0.30)
    margin_of_safety: float = Field(default=0.20, ge=0.05, le=0.50)
    overvaluation_premium: float = Field(default=0.20, ge=0.05, le=0.60)


class ThesisCreateRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=20)
    thesis: str = Field(min_length=3, max_length=800)
    catalysts: str = Field(default="", max_length=400)
    invalidation_trigger: str = Field(default="", max_length=400)


class RetirementSimRequest(BaseModel):
    initial_capital: float = Field(default=25000.0, ge=0)
    monthly_contribution: float = Field(default=500.0, ge=0)
    years: int = Field(default=20, ge=1, le=50)
    expected_annual_return: float = Field(default=0.08, ge=0.01, le=0.20)
    annual_volatility: float = Field(default=0.15, ge=0.02, le=0.50)


# --- Bloque 2: Global Asset Catalog & Categorization ---

@router.get("/api/v1/assets/categories")
def get_asset_categories() -> dict[str, Any]:
    return catalog_coverage_summary()


@router.get("/api/v1/assets")
def list_global_assets(
    asset_type: Optional[str] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    sector: Optional[str] = None,
    style: Optional[str] = None,
    factor: Optional[str] = None,
    currency: Optional[str] = None,
    market_cap_tier: Optional[str] = None,
    theme: Optional[str] = None,
    query: Optional[str] = None,
    sort_by: str = "quality_score",
) -> dict[str, Any]:
    items = query_catalog(
        asset_type=asset_type,
        country=country,
        region=region,
        sector=sector,
        style=style,
        factor=factor,
        currency=currency,
        market_cap_tier=market_cap_tier,
        theme=theme,
        query=query,
        sort_by=sort_by,
    )
    return {"count": len(items), "asset_types": ASSET_TYPES, "items": items, "fetched_at": datetime.now(timezone.utc).isoformat()}


# --- Bloque 3 & 8: Professional Analysis & 4-Price Mathematical Valuation ---

@router.get("/api/v1/analysis/{symbol}")
def full_asset_analysis(symbol: str) -> dict[str, Any]:
    asset = find_catalog_asset(symbol)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"Activo '{symbol}' no encontrado en el catálogo global.")
    series = generate_historical_series(float(asset["price"]) * 0.80, days=260, seed=abs(hash(asset["ticker"])) % 10000)
    scale = float(asset["price"]) / series[-1]
    series = [round(p * scale, 2) for p in series]
    return {
        "asset": asset,
        "valuation_4_prices": estimate_asset_prices(asset),
        "analysis": compute_technical_and_risk_analysis(series, asset),
        "live_quote": build_live_quote(asset["ticker"]),
        "disclaimer": "Análisis cuantitativo informativo; no constituye asesoramiento financiero.",
    }


@router.post("/api/v1/valuation/estimate")
def interactive_price_estimation(req: ValuationEstimateRequest) -> dict[str, Any]:
    asset = find_catalog_asset(req.symbol)
    if asset is None:
        return {
            "ticker": req.symbol.upper(),
            "status": "insufficient_data",
            "reason": f"No hay datos fundamentales verificados para '{req.symbol.upper()}'.",
        }
    return estimate_asset_prices(
        asset,
        wacc=req.wacc,
        growth_g=req.growth_g,
        margin_of_safety=req.margin_of_safety,
        overvaluation_premium=req.overvaluation_premium,
    )


# --- Bloque 4 & 6: Model Portfolios, Theses, Deviations, Comparator, Monte Carlo, Tax & 10 Suggestions ---

@router.get("/api/v1/suggestions")
def get_investment_suggestions(category: str = "all") -> dict[str, Any]:
    return generate_suggestions(category=category)


@router.get("/api/v1/model-portfolios")
def get_model_portfolios() -> dict[str, Any]:
    return {"count": len(MODEL_PORTFOLIOS), "portfolios": MODEL_PORTFOLIOS}


@router.get("/api/v1/portfolio/deviations")
def get_portfolio_deviations() -> dict[str, Any]:
    positions = _db.list_positions()
    total_val = sum(float(p["shares"]) * float(p["avg_cost"]) for p in positions) or 1.0
    enriched = [{**p, "weight": round((float(p["shares"]) * float(p["avg_cost"])) / total_val, 4)} for p in positions]
    return analyze_portfolio_deviations(enriched)


@router.get("/api/v1/compare")
def compare_multiple_assets(symbols: str = Query(default="MSFT,V,ITX.MC,VWCE.DE,SPY")) -> dict[str, Any]:
    sym_list = [s.strip() for s in symbols.split(",") if s.strip()]
    return compare_assets(sym_list)


@router.post("/api/v1/simulators/retirement")
def run_retirement_simulator(req: RetirementSimRequest) -> dict[str, Any]:
    return simulate_retirement_monte_carlo(
        initial_capital=req.initial_capital,
        monthly_contribution=req.monthly_contribution,
        years=req.years,
        expected_annual_return=req.expected_annual_return,
        annual_volatility=req.annual_volatility,
    )


@router.get("/api/v1/tax/estimate")
def get_tax_estimate(
    country: str = "ES",
    realized_gain: float = Query(default=10000.0, ge=0),
    dividends: float = Query(default=1500.0, ge=0),
) -> dict[str, Any]:
    return estimate_country_tax(country, realized_gain, dividends)


@router.get("/api/v1/theses")
def list_theses(ticker: Optional[str] = None) -> dict[str, Any]:
    return {"theses": _db.list_notes(ticker)}


@router.post("/api/v1/theses")
def create_thesis(req: ThesisCreateRequest) -> dict[str, Any]:
    body = f"TESIS: {req.thesis} | CATALIZADORES: {req.catalysts} | INVALIDACIÓN: {req.invalidation_trigger}"
    return _db.add_note(req.ticker, body, author="inversor")


# --- Bloque 5: Mandatory GitHub Update Checker ---

@router.get("/api/v1/updater/check")
def check_update(
    platform: Optional[str] = None,
    grace_days: int = Query(default=3, ge=0, le=14),
    simulate_latest: Optional[str] = None,
) -> dict[str, Any]:
    return check_for_mandatory_update(platform=platform, grace_days=grace_days, simulate_latest=simulate_latest)


# --- Bloque 7: Real-Time Quotes (WebSocket + REST Batch + Individual) & Live Charts ---

@router.get("/api/v1/quotes/batch")
def get_quotes_batch(
    symbols: str = Query(default="MSFT,V,ITX.MC,VWCE.DE,SPY"),
    tick_seq: int = Query(default=0, ge=0),
) -> JSONResponse:
    sym_list = [s.strip() for s in symbols.split(",") if s.strip()]
    data = build_batch_quotes(sym_list, tick_seq=tick_seq)
    return JSONResponse(content=data, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})


@router.get("/api/v1/quotes/{symbol}")
def get_single_quote(symbol: str, tick_seq: int = Query(default=0, ge=0)) -> JSONResponse:
    data = build_live_quote(symbol, tick_seq=tick_seq)
    return JSONResponse(content=data, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})


@router.get("/api/v1/charts/{symbol}")
def get_realtime_chart(
    symbol: str,
    points: int = Query(default=60, ge=10, le=260),
    tick_seq: int = Query(default=0, ge=0),
) -> JSONResponse:
    data = build_realtime_chart(symbol, points=points, tick_seq=tick_seq)
    return JSONResponse(content=data, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})


@router.websocket("/api/v1/quotes/stream")
async def stream_realtime_quotes(websocket: WebSocket) -> None:
    """Live WebSocket streaming endpoint for equities, ETFs, and all asset classes."""
    await websocket.accept()
    raw_syms = websocket.query_params.get("symbols", "MSFT,V,VWCE.DE,SPY")
    symbols = [s.strip().upper() for s in raw_syms.split(",") if s.strip()] or ["MSFT", "SPY"]
    interval = max(0.2, min(30.0, float(websocket.query_params.get("interval", "2.0"))))
    max_ticks = int(websocket.query_params.get("max_ticks", "0"))
    tick = 1
    try:
        while True:
            payload = build_batch_quotes(symbols, tick_seq=tick)
            await websocket.send_json(payload)
            if max_ticks > 0 and tick >= max_ticks:
                await websocket.close()
                break
            tick += 1
            await asyncio.sleep(interval)
    except WebSocketDisconnect:
        return
