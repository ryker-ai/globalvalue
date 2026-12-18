"""Module A (Buffett & Dividend Growers scoring) and Module E (Conditional Signals)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional, Sequence

import numpy as np

from packages.prediction_engine.engine import assert_probabilistic_language

VALID_MOAT_TAGS = {
    "brand",
    "switching_cost",
    "network_effect",
    "cost_advantage",
    "regulatory",
    "distribution_scale",
    "patents",
    "none",
}


@dataclass(frozen=True)
class MoatTag:
    tag: str
    confidence: float  # 0.0 to 1.0


@dataclass(frozen=True)
class BuffettScoreBreakdown:
    total: float
    valuation: float  # /30
    quality: float  # /30
    moat: float  # /25
    growth: float  # /15
    moat_tags: list[dict[str, Any]]
    dividend_summary: dict[str, Any]
    eligible: bool
    ineligible_reason: Optional[str]
    details_json: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_buffett_score(fundamentals: dict[str, Any]) -> BuffettScoreBreakdown:
    """Compute Module A Buffett score (0-100) + Dividend Growers sustainability."""
    market_cap_m = float(fundamentals.get("market_cap_usd_m", 0.0))
    avg_volume = float(fundamentals.get("avg_daily_volume", 0.0))
    is_otc = bool(fundamentals.get("is_otc", False))
    price = float(fundamentals.get("price", 0.0))

    eligible = True
    ineligible_reason: Optional[str] = None
    if is_otc or price < 1.0:
        eligible = False
        ineligible_reason = "Excluido por filtro OTC/penny stock."
    elif market_cap_m < 50.0:
        eligible = False
        ineligible_reason = "Capitalización inferior a 50M USD."
    elif avg_volume < 100_000:
        eligible = False
        ineligible_reason = "Volumen diario medio inferior a 100.000 acciones."

    # 1. Valuation (0-30)
    pe = float(fundamentals.get("pe_ratio", 35.0))
    fcf_yield = float(fundamentals.get("fcf_yield_pct", 2.0))
    ev_ebitda = float(fundamentals.get("ev_ebitda", 20.0))
    val_pe = max(0.0, min(12.0, (28.0 - pe) / 18.0 * 12.0))
    val_fcf = max(0.0, min(10.0, fcf_yield / 7.0 * 10.0))
    val_ev = max(0.0, min(8.0, (18.0 - ev_ebitda) / 12.0 * 8.0))
    valuation = round(val_pe + val_fcf + val_ev, 2)

    # 2. Quality (0-30)
    roe = float(fundamentals.get("roe_pct", 10.0))
    roic = float(fundamentals.get("roic_pct", 8.0))
    debt_to_equity = float(fundamentals.get("debt_to_equity", 1.0))
    op_margin = float(fundamentals.get("operating_margin_pct", 10.0))
    qual_roe = max(0.0, min(10.0, roe / 22.0 * 10.0))
    qual_roic = max(0.0, min(10.0, roic / 18.0 * 10.0))
    qual_debt = max(0.0, min(5.0, (1.5 - debt_to_equity) / 1.5 * 5.0))
    qual_margin = max(0.0, min(5.0, op_margin / 25.0 * 5.0))
    quality = round(qual_roe + qual_roic + qual_debt + qual_margin, 2)

    # 3. Moat (0-25)
    raw_tags = fundamentals.get("moat_tags") or [{"tag": "none", "confidence": 0.2}]
    normalized_tags = []
    for item in raw_tags:
        tag = item.get("tag", "none")
        if tag not in VALID_MOAT_TAGS:
            tag = "none"
        conf = max(0.0, min(1.0, float(item.get("confidence", 0.5))))
        normalized_tags.append({"tag": tag, "confidence": round(conf, 2)})
    active_confs = [t["confidence"] for t in normalized_tags if t["tag"] != "none"]
    moat = round(min(25.0, sum(active_confs) * 14.0), 2)

    # 4. Growth (0-15)
    rev_cagr_5y = float(fundamentals.get("revenue_cagr_5y_pct", 4.0))
    eps_cagr_5y = float(fundamentals.get("eps_cagr_5y_pct", 5.0))
    growth = round(
        max(0.0, min(7.5, rev_cagr_5y / 14.0 * 7.5)) + max(0.0, min(7.5, eps_cagr_5y / 16.0 * 7.5)),
        2,
    )

    total = round(min(100.0, valuation + quality + moat + growth), 2)

    # Dividend Growers (Module A3)
    div_years = int(fundamentals.get("dividend_consecutive_years", 0))
    div_yield = float(fundamentals.get("dividend_yield_pct", 0.0))
    payout_ratio = float(fundamentals.get("payout_ratio_pct", 0.0))
    dps_growth_3y = float(fundamentals.get("dps_growth_3y_pct", 0.0))
    dps_growth_5y = float(fundamentals.get("dps_growth_5y_pct", 0.0))
    fcf_coverage = float(fundamentals.get("fcf_dividend_coverage", 0.0))
    chowder_number = round(div_yield + dps_growth_5y, 2)

    sustainable = (
        div_years >= 5
        and payout_ratio < 60.0
        and fcf_coverage > 1.5
        and debt_to_equity < 0.6
    )
    passes_chowder = div_years >= 5 and chowder_number >= 12.0

    dividend_summary = {
        "consecutive_years": div_years,
        "tier": "20y+" if div_years >= 20 else ("10y+" if div_years >= 10 else ("5y+" if div_years >= 5 else "none")),
        "ttm_yield_pct": round(div_yield, 2),
        "payout_ratio_pct": round(payout_ratio, 2),
        "dps_growth_3y_pct": round(dps_growth_3y, 2),
        "dps_growth_5y_pct": round(dps_growth_5y, 2),
        "fcf_coverage": round(fcf_coverage, 2),
        "debt_to_equity": round(debt_to_equity, 2),
        "chowder_number": chowder_number,
        "passes_chowder_rule": passes_chowder,
        "sustainable": sustainable,
    }

    details_json = {
        "valuation": {"pe_ratio": pe, "fcf_yield_pct": fcf_yield, "ev_ebitda": ev_ebitda, "score": valuation},
        "quality": {"roe_pct": roe, "roic_pct": roic, "debt_to_equity": debt_to_equity, "operating_margin_pct": op_margin, "score": quality},
        "moat": {"tags": normalized_tags, "score": moat},
        "growth": {"revenue_cagr_5y_pct": rev_cagr_5y, "eps_cagr_5y_pct": eps_cagr_5y, "score": growth},
    }

    return BuffettScoreBreakdown(
        total=total,
        valuation=valuation,
        quality=quality,
        moat=moat,
        growth=growth,
        moat_tags=normalized_tags,
        dividend_summary=dividend_summary,
        eligible=eligible,
        ineligible_reason=ineligible_reason,
        details_json=details_json,
    )


@dataclass(frozen=True)
class SignalCondition:
    name: str
    met: bool
    actual_value: Any
    threshold: str
    evaluated_at: str


@dataclass(frozen=True)
class ConditionalSignal:
    ticker: str
    signal_type: str  # ESCENARIO_REDUCCION | MANTENER | ESCENARIO_COMPRA | ESPERAR
    label: str
    historical_hit_rate: float
    low_reliability: bool
    conditions: list[dict[str, Any]]
    disclaimer: str = "Evaluación condicional basada en reglas estadísticas; no es garantía ni orden."
    evaluated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_conditional_signal(
    *,
    ticker: str,
    buffett_score: float,
    buffett_score_delta: float,
    valuation_percentile: float,
    valuation_high_metrics_count: int,
    current_price: float,
    p10_60d: float,
    p90_60d: float,
    direction_prob_60d: float,
    sentiment_7d: float,
    critical_news_impact: float,
    price_history: Optional[Sequence[float]] = None,
) -> ConditionalSignal:
    """Evaluate Module E conditional decision rules with historical hit rate & explainability."""
    now = datetime.now(timezone.utc).isoformat()

    # Bearish / Reduce conditions (Module E3)
    c_score_drop = buffett_score_delta <= -10.0
    c_overvalued = valuation_percentile > 85.0 and valuation_high_metrics_count >= 2
    c_p90_below = p90_60d < current_price
    c_neg_sent = sentiment_7d < -0.4
    c_crit_news = critical_news_impact < -0.7

    # Buy window conditions
    c_buy_score = buffett_score >= 70.0
    c_buy_val = valuation_percentile < 40.0
    c_buy_dir = direction_prob_60d > 0.55
    c_buy_p10 = p10_60d > current_price * 0.95
    c_buy_sent = sentiment_7d >= 0.0

    # Hold conditions
    c_hold_score = buffett_score_delta > -10.0
    c_hold_val = 30.0 <= valuation_percentile <= 70.0
    c_hold_dir = direction_prob_60d > 0.40
    c_hold_sent = sentiment_7d >= -0.2

    conditions = [
        SignalCondition("Caída Buffett Score ≥ 10 pts", c_score_drop, round(buffett_score_delta, 2), "≤ -10", now),
        SignalCondition("Percentil valoración > 85 (2+ métricas)", c_overvalued, f"p{valuation_percentile:.0f} ({valuation_high_metrics_count}m)", "> p85 & ≥2", now),
        SignalCondition("Escenario P90 (60d) < precio actual", c_p90_below, round(p90_60d, 2), f"< {current_price:.2f}", now),
        SignalCondition("Sentimiento 7d < -0.4", c_neg_sent, round(sentiment_7d, 2), "< -0.4", now),
        SignalCondition("Noticia crítica (impact < -0.7)", c_crit_news, round(critical_news_impact, 2), "< -0.7", now),
        SignalCondition("Buffett Score ≥ 70", c_buy_score, round(buffett_score, 2), "≥ 70", now),
        SignalCondition("Percentil valoración < 40", c_buy_val, f"p{valuation_percentile:.0f}", "< p40", now),
        SignalCondition("Prob. direccional 60d > 55%", c_buy_dir, round(direction_prob_60d, 3), "> 0.55", now),
        SignalCondition("P10 (60d) > 95% precio actual", c_buy_p10, round(p10_60d, 2), f"> {current_price * 0.95:.2f}", now),
        SignalCondition("Sentimiento 7d ≥ 0", c_buy_sent, round(sentiment_7d, 2), "≥ 0.0", now),
    ]

    if c_score_drop or c_overvalued or c_p90_below or c_neg_sent or c_crit_news:
        signal_type = "SEÑAL_BAJISTA"
        label = "Señal bajista (evaluar reducción)"
        expected_sign = -1
    elif c_buy_score and c_buy_val and c_buy_dir and c_buy_p10 and c_buy_sent:
        signal_type = "ESCENARIO_COMPRA"
        label = "Escenario de compra (evaluación condicional)"
        expected_sign = 1
    elif c_hold_score and c_hold_val and c_hold_dir and c_hold_sent:
        signal_type = "MANTENER"
        label = "Escenario de mantenimiento"
        expected_sign = 1
    else:
        signal_type = "ESPERAR"
        label = "Esperar confirmación estadística"
        expected_sign = 0

    # Historical hit rate over rolling 24-month windows (60d forward realized return)
    hit_rate = _compute_historical_signal_hit_rate(price_history, expected_sign)
    low_reliability = hit_rate < 0.50

    assert_probabilistic_language(label)

    return ConditionalSignal(
        ticker=ticker.upper(),
        signal_type=signal_type,
        label=label,
        historical_hit_rate=round(hit_rate, 4),
        low_reliability=low_reliability,
        conditions=[asdict(c) for c in conditions],
    )


def _compute_historical_signal_hit_rate(price_history: Optional[Sequence[float]], expected_sign: int) -> float:
    if not price_history or len(price_history) < 180:
        return 0.45  # Conservative low-reliability fallback when history is short
    arr = np.asarray(price_history, dtype=float)
    horizon = 60
    start = max(60, len(arr) - 504)
    hits = 0
    total = 0
    for idx in range(start, len(arr) - horizon, 10):
        ma60 = float(np.mean(arr[idx - 60 : idx]))
        fwd_ret = (arr[idx + horizon] - arr[idx]) / max(arr[idx], 1e-9)
        if expected_sign > 0:
            if arr[idx] >= ma60 * 0.96:
                total += 1
                if fwd_ret > 0:
                    hits += 1
        elif expected_sign < 0:
            if arr[idx] < ma60 * 1.02:
                total += 1
                if fwd_ret < 0:
                    hits += 1
        else:
            total += 1
            if abs(fwd_ret) < 0.12:
                hits += 1
    if total == 0:
        return 0.48
    return hits / total
