"""GlobalValue v5.0 FastAPI Routes (Reglas Permanentes 15, 16, 17, 18 y 19).

Exposes:
- R15 Editable Multi-Portfolio CRUD, operations, move, duplicate, bulk edit, undo, audit, import/export
- R16 Editable & Simulable Returns (TWR/MWR, attribution, benchmarks, Monte Carlo P5-P95, What-If, saved scenarios)
- R17 Global Coverage (1,050+ assets, 50 countries, 11 types, cross-verification, data-error reports)
- R18 Continuous Learning (lessons, ingestion, contextual asset fit, portfolio alpha/bias/Buffett analysis, progress)
- R19 Continuous Excellence Audit (gap identification & prioritization)
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from services.bff.app.coverage_engine import (
    DataReportStore,
    cross_verify_symbol,
    get_coverage_summary_v5,
    query_expanded_universe,
)
from services.bff.app.excellence_engine import run_excellence_audit
from services.bff.app.learning_engine import (
    ContinuousLearningStore,
    analyze_portfolio_for_learning,
    contextual_asset_lesson,
)
from services.bff.app.portfolio_manager import EditablePortfolioStore
from services.bff.app.returns_engine import (
    ReturnScenarioStore,
    compute_portfolio_returns,
    simulate_returns,
    simulate_what_if,
)

router = APIRouter(prefix="/api/v1", tags=["v5.0 Editable Portfolio, Returns, Coverage & Learning"])

_portfolio_store = EditablePortfolioStore()
_scenario_store = ReturnScenarioStore()
_report_store = DataReportStore()
_learning_store = ContinuousLearningStore()


# --- Pydantic Payloads ---
class PortfolioCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    objective: str = "Crecimiento a largo plazo"
    horizon_years: int = Field(10, ge=1, le=60)
    risk_profile: str = "moderado"
    base_currency: str = "EUR"


class PortfolioUpdateRequest(BaseModel):
    name: Optional[str] = None
    objective: Optional[str] = None
    horizon_years: Optional[int] = Field(None, ge=1, le=60)
    risk_profile: Optional[str] = None
    base_currency: Optional[str] = None


class PositionCreateRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    quantity: float = Field(..., gt=0)
    entry_price: float = Field(..., gt=0)
    entry_date: Optional[str] = None
    fees: float = Field(0.0, ge=0)
    currency: Optional[str] = None
    asset_type: Optional[str] = None
    country: Optional[str] = None
    notes: str = ""
    tags: list[str] = Field(default_factory=list)
    thesis: str = ""
    target_weight: float = Field(0.0, ge=0, le=100)


class PositionUpdateRequest(BaseModel):
    symbol: Optional[str] = None
    quantity: Optional[float] = Field(None, gt=0)
    entry_price: Optional[float] = Field(None, gt=0)
    entry_date: Optional[str] = None
    fees: Optional[float] = Field(None, ge=0)
    currency: Optional[str] = None
    asset_type: Optional[str] = None
    country: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[list[str]] = None
    thesis: Optional[str] = None
    target_weight: Optional[float] = Field(None, ge=0, le=100)


class PositionMoveRequest(BaseModel):
    target_portfolio_id: int


class BulkEditRequest(BaseModel):
    edits: list[dict[str, Any]]


class OperationCreateRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    op_type: str = Field(..., description="buy | sell | dividend | split | rights_issue | adjustment")
    quantity: float = Field(..., gt=0)
    price: float = Field(..., ge=0)
    fees: float = Field(0.0, ge=0)
    currency: str = "USD"
    op_date: Optional[str] = None
    notes: str = ""


class ImportPositionsRequest(BaseModel):
    format: str = "csv"
    content: str


class ReturnSimulateRequest(BaseModel):
    initial_capital: float = Field(25000.0, ge=0)
    expected_return_pct: float = Field(8.5, ge=-30.0, le=40.0)
    volatility_pct: float = Field(15.0, ge=1.0, le=80.0)
    inflation_pct: float = Field(2.5, ge=0.0, le=20.0)
    horizon_years: int = Field(15, ge=1, le=50)
    monthly_contribution: float = Field(300.0, ge=0.0)
    reinvest_dividends: bool = True
    dividend_yield_pct: float = Field(2.0, ge=0.0, le=15.0)
    fee_bps: float = Field(25.0, ge=0.0, le=500.0)
    tax_rate_pct: float = Field(19.0, ge=0.0, le=55.0)
    fx_shift_pct: float = Field(0.0, ge=-30.0, le=30.0)
    mc_runs: int = Field(250, ge=50, le=1000)
    save_as_name: Optional[str] = None


class WhatIfRequest(BaseModel):
    portfolio_id: int = 1
    overrides: list[dict[str, Any]] = Field(default_factory=list)
    cash_delta: float = 0.0


class ScenarioCompareRequest(BaseModel):
    scenario_ids: list[int]


class DataReportRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    field: str = Field(..., min_length=1)
    reported_value: str = Field(..., min_length=1)
    expected_value: str = ""
    source_observed: str = ""


class KnowledgeIngestRequest(BaseModel):
    slug: str = Field(..., min_length=2)
    category: str = "estrategia"
    title: str = Field(..., min_length=3)
    summary: str = Field(..., min_length=5)
    evidence: str = Field(..., min_length=5)
    source: str = Field(..., min_length=3)
    uncertainty: str = "Evidencia sujeta a cambios de régimen de mercado."
    cadence: str = "semanal"


class ProgressRequest(BaseModel):
    slug: str
    quiz_score: float = Field(100.0, ge=0.0, le=100.0)


# ==============================================================================
# R15 — EDITABLE MULTI-PORTFOLIO ENDPOINTS
# ==============================================================================
@router.get("/portfolios")
def list_portfolios() -> dict[str, Any]:
    return {"portfolios": _portfolio_store.list_portfolios()}


@router.post("/portfolios")
def create_portfolio(payload: PortfolioCreateRequest) -> dict[str, Any]:
    return _portfolio_store.create_portfolio(**payload.model_dump())


@router.get("/portfolios/import-template", response_class=PlainTextResponse)
def get_import_template() -> PlainTextResponse:
    return PlainTextResponse(content=_portfolio_store.import_template_csv(), media_type="text/csv; charset=utf-8")


@router.get("/portfolios/{portfolio_id}")
def get_valued_portfolio(portfolio_id: int, live: bool = Query(False)) -> dict[str, Any]:
    try:
        return _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=live)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/portfolios/{portfolio_id}")
def update_portfolio(portfolio_id: int, payload: PortfolioUpdateRequest) -> dict[str, Any]:
    res = _portfolio_store.update_portfolio(portfolio_id, payload.model_dump())
    if not res:
        raise HTTPException(status_code=404, detail="Cartera no encontrada.")
    return res


@router.delete("/portfolios/{portfolio_id}")
def delete_portfolio(portfolio_id: int) -> dict[str, Any]:
    if not _portfolio_store.delete_portfolio(portfolio_id):
        raise HTTPException(status_code=404, detail="Cartera no encontrada.")
    return {"deleted": True, "portfolio_id": portfolio_id}


@router.post("/portfolios/{portfolio_id}/duplicate")
def duplicate_portfolio(portfolio_id: int, new_name: Optional[str] = None) -> dict[str, Any]:
    res = _portfolio_store.duplicate_portfolio(portfolio_id, new_name=new_name)
    if not res:
        raise HTTPException(status_code=404, detail="Cartera origen no encontrada.")
    return res


@router.post("/portfolios/{portfolio_id}/positions")
def add_position(portfolio_id: int, payload: PositionCreateRequest) -> dict[str, Any]:
    try:
        item = _portfolio_store.add_position(portfolio_id, **payload.model_dump())
        valued = _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=False)
        return {"item": item, "summary": valued["summary"], "metrics": valued["metrics"]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.patch("/portfolios/{portfolio_id}/positions/{item_id}")
def edit_position(portfolio_id: int, item_id: int, payload: PositionUpdateRequest) -> dict[str, Any]:
    try:
        item = _portfolio_store.update_position(portfolio_id, item_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if not item:
        raise HTTPException(status_code=404, detail="Posición no encontrada.")
    valued = _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=False)
    return {"item": item, "summary": valued["summary"], "metrics": valued["metrics"]}


@router.delete("/portfolios/{portfolio_id}/positions/{item_id}")
def delete_position(portfolio_id: int, item_id: int) -> dict[str, Any]:
    if not _portfolio_store.delete_position(portfolio_id, item_id):
        raise HTTPException(status_code=404, detail="Posición no encontrada.")
    valued = _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=False)
    return {"deleted": True, "can_undo": True, "summary": valued["summary"]}


@router.post("/portfolios/{portfolio_id}/positions/{item_id}/move")
def move_position(portfolio_id: int, item_id: int, payload: PositionMoveRequest) -> dict[str, Any]:
    try:
        res = _portfolio_store.move_position(portfolio_id, item_id, payload.target_portfolio_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    if not res:
        raise HTTPException(status_code=404, detail="Posición no encontrada o cartera destino igual a origen.")
    return {"moved": True, "item": res}


@router.post("/portfolios/{portfolio_id}/positions/bulk-edit")
def bulk_edit_positions(portfolio_id: int, payload: BulkEditRequest) -> dict[str, Any]:
    return _portfolio_store.bulk_edit_positions(portfolio_id, payload.edits)


@router.post("/portfolios/{portfolio_id}/undo")
def undo_portfolio_action(portfolio_id: int) -> dict[str, Any]:
    return _portfolio_store.undo_last_action(portfolio_id)


@router.post("/portfolios/{portfolio_id}/operations")
def add_portfolio_operation(portfolio_id: int, payload: OperationCreateRequest) -> dict[str, Any]:
    try:
        op = _portfolio_store.add_operation(portfolio_id, **payload.model_dump())
        return {"operation": op}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/portfolios/{portfolio_id}/operations")
def list_portfolio_operations(portfolio_id: int) -> dict[str, Any]:
    return {"operations": _portfolio_store.list_operations(portfolio_id)}


@router.get("/portfolios/{portfolio_id}/audit")
def list_portfolio_audit(portfolio_id: int) -> dict[str, Any]:
    return {"audit": _portfolio_store.list_audit(portfolio_id)}


@router.post("/portfolios/{portfolio_id}/import")
def import_portfolio_positions(portfolio_id: int, payload: ImportPositionsRequest) -> dict[str, Any]:
    try:
        return _portfolio_store.import_positions(portfolio_id, fmt=payload.format, content=payload.content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/portfolios/{portfolio_id}/export", response_class=PlainTextResponse)
def export_portfolio_data(portfolio_id: int, format: str = Query("csv")) -> PlainTextResponse:
    try:
        content, media = _portfolio_store.export_portfolio(portfolio_id, fmt=format)
        return PlainTextResponse(content=content, media_type=media)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==============================================================================
# R16 — EDITABLE & SIMULABLE RETURNS ENDPOINTS
# ==============================================================================
@router.get("/returns/portfolio/{portfolio_id}")
def get_portfolio_returns(portfolio_id: int, live: bool = Query(False)) -> dict[str, Any]:
    try:
        valued = _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=live)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return compute_portfolio_returns(valued)


@router.post("/returns/simulate")
def run_returns_simulation(payload: ReturnSimulateRequest) -> dict[str, Any]:
    data = payload.model_dump()
    save_name = data.pop("save_as_name", None)
    sim = simulate_returns(**data)
    saved = _scenario_store.save(save_name, sim) if save_name else None
    return {**sim, "saved_scenario": saved}


@router.post("/returns/what-if")
def run_what_if(payload: WhatIfRequest) -> dict[str, Any]:
    try:
        valued = _portfolio_store.get_valued_portfolio(payload.portfolio_id, allow_live=False)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return simulate_what_if(valued, overrides=payload.overrides, cash_delta=payload.cash_delta)


@router.get("/returns/scenarios")
def list_return_scenarios() -> dict[str, Any]:
    return {"scenarios": _scenario_store.list_all()}


@router.post("/returns/scenarios/compare")
def compare_return_scenarios(payload: ScenarioCompareRequest) -> dict[str, Any]:
    items = []
    for sid in payload.scenario_ids:
        sc = _scenario_store.get(sid)
        if sc:
            items.append({
                "id": sc["id"],
                "name": sc["name"],
                "hypotheses": sc["hypotheses"],
                "base_final_nominal": sc["result"]["scenarios"]["base"]["final_nominal"],
                "base_final_real": sc["result"]["scenarios"]["base"]["final_real"],
                "mc_p50": sc["result"]["monte_carlo"]["p50"],
                "mc_p5": sc["result"]["monte_carlo"]["p5"],
                "mc_p95": sc["result"]["monte_carlo"]["p95"],
            })
    return {"compared": items, "count": len(items)}


@router.get("/returns/scenarios/{scenario_id}/export", response_class=PlainTextResponse)
def export_return_scenario(scenario_id: int, format: str = Query("csv")) -> PlainTextResponse:
    try:
        content, media = _scenario_store.export_scenario(scenario_id, fmt=format)
        return PlainTextResponse(content=content, media_type=media)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ==============================================================================
# R17 — GLOBAL COVERAGE (1050+ ASSETS / 50 COUNTRIES) & CROSS-VERIFICATION
# ==============================================================================
@router.get("/coverage/summary")
def coverage_summary_v5() -> dict[str, Any]:
    return get_coverage_summary_v5()


@router.get("/coverage/universe")
def coverage_universe_v5(
    asset_type: Optional[str] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1500),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return query_expanded_universe(
        asset_type=asset_type, country=country, region=region, query=q, limit=limit, offset=offset
    )


@router.get("/coverage/cross-check/{symbol}")
def coverage_cross_check(symbol: str, live: bool = Query(False)) -> dict[str, Any]:
    return cross_verify_symbol(symbol, allow_live=live)


@router.post("/coverage/reports")
def submit_data_report(payload: DataReportRequest) -> dict[str, Any]:
    return _report_store.submit(**payload.model_dump())


@router.get("/coverage/reports")
def list_data_reports() -> dict[str, Any]:
    return {"reports": _report_store.list_all()}


# ==============================================================================
# R18 — CONTINUOUS STRATEGY LEARNING ENGINE
# ==============================================================================
@router.get("/learning/lessons")
def list_learning_lessons(cadence: Optional[str] = None, category: Optional[str] = None) -> dict[str, Any]:
    return _learning_store.list_lessons(cadence=cadence, category=category)


@router.post("/learning/ingest")
def ingest_learning_knowledge(payload: KnowledgeIngestRequest) -> dict[str, Any]:
    try:
        return _learning_store.ingest_knowledge(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/learning/contextual/{symbol}")
def get_contextual_learning(symbol: str) -> dict[str, Any]:
    return contextual_asset_lesson(symbol)


@router.post("/learning/analyze-portfolio/{portfolio_id}")
def analyze_portfolio_learning(portfolio_id: int) -> dict[str, Any]:
    try:
        valued = _portfolio_store.get_valued_portfolio(portfolio_id, allow_live=False)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return analyze_portfolio_for_learning(valued)


@router.get("/learning/progress")
def get_learning_progress() -> dict[str, Any]:
    return _learning_store.get_progress()


@router.post("/learning/progress")
def mark_learning_progress(payload: ProgressRequest) -> dict[str, Any]:
    try:
        return _learning_store.mark_progress(payload.slug, payload.quiz_score)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ==============================================================================
# R19 — CONTINUOUS EXCELLENCE AUDIT
# ==============================================================================
@router.get("/excellence/audit")
def excellence_audit() -> dict[str, Any]:
    return run_excellence_audit()
