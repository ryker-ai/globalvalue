"""GlobalValue v3.1 API Router: Conversational AI (Regla 4) + Creative Pro Tools (Reglas 6 & 7).

Endpoints:
- POST /api/v1/ai/chat & POST /api/v1/ai/chat/stream (SSE)
- GET/DELETE /api/v1/ai/conversations (RGPD export & erasure)
- POST /api/v1/simulators/fire (Financial Independence Retire Early)
- GET /api/v1/valuation/sensitivity/{symbol} (3x3 WACC x g DCF sensitivity + scenarios)
- GET /api/v1/fx/convert (Multi-currency conversion)
- GET /api/v1/assets/{symbol}/similar («Activos parecidos a este»)
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from services.bff.app.ai_assistant import (
    AI_FOOTER_DISCLAIMER,
    AI_MODES,
    answer_user_question,
    build_realtime_context,
    stream_answer_chunks,
)
from services.bff.app.catalog import GLOBAL_ASSET_CATALOG, find_catalog_asset
from services.bff.app.database import BffDatabase
from services.bff.app.valuation import estimate_asset_prices

router = APIRouter()
_db = BffDatabase()

# Reference FX rates vs USD (transparent, clearly marked as reference rates)
FX_RATES_VS_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.95,
    "GBP": 0.79,
    "CHF": 0.89,
    "JPY": 154.0,
    "CAD": 1.42,
    "AUD": 1.56,
    "HKD": 7.78,
    "SEK": 10.95,
    "DKK": 7.08,
    "SGD": 1.35,
    "BRL": 6.05,
    "MXN": 20.15,
    "INR": 84.8,
    "KRW": 1430.0,
    "TWD": 32.5,
    "ZAR": 18.1,
}


class AiChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1500)
    mode: str = Field(default="auto")
    viewed_symbol: Optional[str] = None
    compare_symbols: list[str] = Field(default_factory=list)
    screen_name: str = Field(default="inicio")
    history: list[dict[str, str]] = Field(default_factory=list)
    consent_accepted: bool = Field(default=True)


class FireSimRequest(BaseModel):
    current_net_worth: float = Field(default=50000.0, ge=0)
    annual_expenses: float = Field(default=30000.0, gt=0)
    monthly_savings: float = Field(default=1200.0, ge=0)
    expected_real_return: float = Field(default=0.06, ge=0.01, le=0.15)
    safe_withdrawal_rate: float = Field(default=0.04, ge=0.02, le=0.06)


# --- Regla 4: Conversational AI Endpoints ---

@router.get("/api/v1/ai/modes")
def list_ai_modes() -> dict[str, Any]:
    return {"modes": AI_MODES, "footer_disclaimer": AI_FOOTER_DISCLAIMER}


@router.post("/api/v1/ai/chat")
def ai_chat(req: AiChatRequest) -> dict[str, Any]:
    if not req.consent_accepted:
        raise HTTPException(
            status_code=403,
            detail="Debes aceptar el consentimiento de privacidad antes de utilizar el asistente de IA.",
        )
    ctx = build_realtime_context(
        positions=_db.list_positions(),
        watchlist=_db.list_watchlist(),
        viewed_symbol=req.viewed_symbol,
        compare_symbols=req.compare_symbols,
        screen_name=req.screen_name,
    )
    result = answer_user_question(
        question=req.question,
        mode=req.mode,
        context=ctx,
        history=req.history,
    )
    _db.add_note("AI_CHAT", f"[{result['mode']}] Q: {req.question[:160]} | A: {result['answer'][:220]}", author="ai_assistant")
    return result


@router.post("/api/v1/ai/chat/stream")
def ai_chat_stream(req: AiChatRequest) -> StreamingResponse:
    if not req.consent_accepted:
        raise HTTPException(status_code=403, detail="Consentimiento de IA requerido.")
    ctx = build_realtime_context(
        positions=_db.list_positions(),
        watchlist=_db.list_watchlist(),
        viewed_symbol=req.viewed_symbol,
        compare_symbols=req.compare_symbols,
        screen_name=req.screen_name,
    )
    result = answer_user_question(question=req.question, mode=req.mode, context=ctx, history=req.history)
    return StreamingResponse(stream_answer_chunks(result["answer"]), media_type="text/event-stream")


@router.get("/api/v1/ai/conversations")
def list_ai_conversations() -> dict[str, Any]:
    return {"conversations": _db.list_notes("AI_CHAT"), "footer_disclaimer": AI_FOOTER_DISCLAIMER}


@router.delete("/api/v1/ai/conversations")
def delete_ai_conversations() -> dict[str, Any]:
    with _db._connect() as conn:
        cur = conn.execute("DELETE FROM notes WHERE entity_id = 'AI_CHAT'")
    return {"erased": True, "deleted_count": cur.rowcount}


# --- Reglas 6 & 7: Creative High-Value Investor Tools ---

@router.post("/api/v1/simulators/fire")
def simulate_fire(req: FireSimRequest) -> dict[str, Any]:
    """Regla 7.2: Financial Independence Retire Early (FIRE) target & timeline calculator."""
    fire_number = round(req.annual_expenses / req.safe_withdrawal_rate, 2)
    wealth = req.current_net_worth
    months = 0
    monthly_r = (1.0 + req.expected_real_return) ** (1.0 / 12.0) - 1.0
    while wealth < fire_number and months < 720:
        wealth = wealth * (1.0 + monthly_r) + req.monthly_savings
        months += 1
    years = round(months / 12.0, 1)
    target_year = datetime.now(timezone.utc).year + math.ceil(years)
    return {
        "fire_target_number": fire_number,
        "current_net_worth": req.current_net_worth,
        "progress_pct": round(min(100.0, (req.current_net_worth / fire_number) * 100.0), 1),
        "years_to_fire": years,
        "estimated_fire_year": target_year,
        "safe_withdrawal_rate_pct": round(req.safe_withdrawal_rate * 100.0, 2),
        "disclaimer": "Simulación financiera orientativa en términos reales; no garantiza rentabilidad.",
    }


@router.get("/api/v1/valuation/sensitivity/{symbol}")
def valuation_sensitivity_matrix(symbol: str) -> dict[str, Any]:
    """Regla 7.1: 3x3 WACC x growth sensitivity matrix + Bear/Base/Bull scenarios."""
    asset = find_catalog_asset(symbol)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"Activo '{symbol}' no encontrado.")
    waccs = [0.075, 0.09, 0.11]
    growths = [0.05, 0.09, 0.13]
    matrix = []
    for w in waccs:
        row = []
        for g in growths:
            est = estimate_asset_prices(asset, wacc=w, growth_g=g)
            row.append({"wacc": w, "growth_g": g, "precio_ideal": est.get("precio_ideal"), "semaforo": est.get("semaforo")})
        matrix.append(row)
    return {
        "ticker": asset["ticker"],
        "current_price": asset["price"],
        "currency": asset["currency"],
        "scenarios": {
            "pesimista": matrix[2][0],
            "base": matrix[1][1],
            "optimista": matrix[0][2],
        },
        "matrix_3x3": matrix,
    }


@router.get("/api/v1/fx/convert")
def convert_currency(
    amount: float = Query(default=1000.0, ge=0),
    from_ccy: str = Query(default="USD"),
    to_ccy: str = Query(default="EUR"),
) -> dict[str, Any]:
    """Regla 7.5: Multi-currency converter with visible exchange rate."""
    f, t = from_ccy.upper(), to_ccy.upper()
    if f not in FX_RATES_VS_USD or t not in FX_RATES_VS_USD:
        raise HTTPException(status_code=400, detail=f"Divisa no soportada ({f} -> {t}).")
    rate = FX_RATES_VS_USD[t] / FX_RATES_VS_USD[f]
    return {
        "amount": amount,
        "from": f,
        "to": t,
        "rate": round(rate, 6),
        "converted_amount": round(amount * rate, 2),
        "source": "GlobalValue FX Reference Table",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/v1/assets/{symbol}/similar")
def find_similar_assets(symbol: str, limit: int = Query(default=4, ge=1, le=10)) -> dict[str, Any]:
    """Regla 7.10: Discovery widget «Activos parecidos a este»."""
    target = find_catalog_asset(symbol)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Activo '{symbol}' no encontrado.")
    scored = []
    for a in GLOBAL_ASSET_CATALOG:
        if a["ticker"] == target["ticker"]:
            continue
        sim = 0
        if a["asset_type"] == target["asset_type"]:
            sim += 3
        if a["sector_gics"] == target["sector_gics"]:
            sim += 3
        if a["style"] == target["style"]:
            sim += 2
        if a["region"] == target["region"]:
            sim += 1
        scored.append((sim, a))
    scored.sort(key=lambda x: (x[0], float(x[1].get("quality_score") or 0)), reverse=True)
    return {
        "target": target["ticker"],
        "similar": [
            {"ticker": a["ticker"], "name": a["name"], "country": a["country_name"], "sector": a["sector_gics"], "price": a["price"], "currency": a["currency"], "similarity_score": s}
            for s, a in scored[:limit]
        ],
    }
