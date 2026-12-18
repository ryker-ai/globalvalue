"""GlobalValue v3.0 Professional Investor Suite (Bloques 4 & 6).

Includes:
- 10 Investment Suggestion Categories with transparent 0-100 scoring, catalysts, risks & sell signals
- Model Portfolios (Buffett, Graham, Lynch, Greenblatt, Klarman, Marks + risk profiles)
- Deviation Analysis (portfolio weights, strategy, thesis, risk/concentration, valuation)
- Multi-Asset Comparator (up to 5 assets)
- Monte Carlo Retirement / DCA Simulator & Basic Country Tax Estimator
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Sequence

import numpy as np

from services.bff.app.catalog import GLOBAL_ASSET_CATALOG, find_catalog_asset
from services.bff.app.valuation import estimate_asset_prices

SUGGESTION_DISCLAIMER = (
    "Sugerencia cuantitativa basada en criterios transparentes de inversión a largo plazo. "
    "Contenido exclusivamente informativo, no asesoramiento financiero personalizado."
)

SUGGESTION_CATEGORIES: list[dict[str, Any]] = [
    {"id": "small_cap_calidad", "label": "Small-cap de calidad con alto potencial"},
    {"id": "quality_descuento", "label": "Quality con descuento"},
    {"id": "baratas_sin_trampa", "label": "Empresas baratas (sin trampas de valor)"},
    {"id": "high_growth", "label": "High growth"},
    {"id": "dividendo_sostenible", "label": "Dividendo sostenible"},
    {"id": "momentum", "label": "Momentum"},
    {"id": "baja_volatilidad", "label": "Baja volatilidad"},
    {"id": "valor_profundo", "label": "Valor profundo"},
    {"id": "tematicas", "label": "Temáticas (IA, salud, renovables, infraestructura)"},
    {"id": "emergentes", "label": "Emergentes (por país y región)"},
]


def generate_suggestions(category: str = "all") -> dict[str, Any]:
    """Generate transparent, auditable investment suggestions across all 10 categories."""
    equities_and_etfs = [a for a in GLOBAL_ASSET_CATALOG if a["asset_type"] in ("acciones", "etfs", "reits")]

    def _matches(a: dict[str, Any], cat: str) -> bool:
        if cat == "small_cap_calidad":
            return a.get("market_cap_tier") in ("micro", "small", "mid") and float(a.get("quality_score") or 0) >= 85
        if cat == "quality_descuento":
            return float(a.get("quality_score") or 0) >= 85 and float(a.get("price") or 0) <= float(a.get("avg_price_3y") or 999999) * 1.05
        if cat == "baratas_sin_trampa":
            return 0 < float(a.get("pe_ratio") or 99) <= 20 and float(a.get("roic_pct") or 0) >= 10
        if cat == "high_growth":
            return float(a.get("revenue_cagr_5y_pct") or 0) >= 14 or float(a.get("eps_cagr_5y_pct") or 0) >= 17
        if cat == "dividendo_sostenible":
            return float(a.get("dividend_yield_pct") or 0) >= 2.0 and int(a.get("dividend_years") or 0) >= 10
        if cat == "momentum":
            return float(a.get("momentum_score") or 0) >= 80
        if cat == "baja_volatilidad":
            return float(a.get("volatility_pct") or 99) <= 19.5
        if cat == "valor_profundo":
            return 0 < float(a.get("pe_ratio") or 99) <= 15
        if cat == "tematicas":
            return any(t in ("IA", "Salud", "Renovables", "Infraestructura", "Semiconductores") for t in a.get("themes", []))
        if cat == "emergentes":
            return a.get("country") in ("CN", "TW", "KR", "IN", "BR", "MX", "ZA") or "Emergentes" in a.get("themes", [])
        return True

    cats_to_run = SUGGESTION_CATEGORIES if category == "all" else [c for c in SUGGESTION_CATEGORIES if c["id"] == category]
    output: list[dict[str, Any]] = []
    for cat in cats_to_run:
        matched = [a for a in equities_and_etfs if _matches(a, cat["id"])]
        items = []
        for a in matched[:6]:
            val = estimate_asset_prices(a)
            items.append({
                "ticker": a["ticker"],
                "name": a["name"],
                "country": a["country_name"],
                "asset_type": a["asset_type"],
                "price": a["price"],
                "currency": a["currency"],
                "score": round(float(a.get("quality_score") or 80.0) * 0.6 + float(a.get("momentum_score") or 65.0) * 0.4, 1),
                "semaforo_precio": val.get("semaforo", "AMARILLO"),
                "precio_ideal": val.get("precio_ideal"),
                "por_que_encaja": f"Cumple criterios cuantitativos de {cat['label']} (calidad {a.get('quality_score')}/100, ROIC {a.get('roic_pct', 'N/A')}%).",
                "catalizadores": ["Expansión de márgenes y reinversión a alto ROIC", "Disciplina de capital y ventajas competitivas"],
                "riesgos": ["Compresión de múltiplos por tipos de interés", f"Volatilidad anual estimada {a.get('volatility_pct')}%"],
                "senal_revision_venta": "Revisar si el ROIC cae por debajo del 10%, deuda/patrimonio supera 1.5x o cotiza >30% sobre precio ideal.",
            })
        output.append({"category_id": cat["id"], "category_label": cat["label"], "count": len(items), "items": items})

    return {
        "categories": output,
        "last_recalculated_at": datetime.now(timezone.utc).isoformat(),
        "recalculation_frequency": "semanal",
        "disclaimer": SUGGESTION_DISCLAIMER,
    }


MODEL_PORTFOLIOS: list[dict[str, Any]] = [
    {"id": "buffett", "name": "Warren Buffett (Calidad & Moat)", "profile": "Moderado / Largo plazo", "weights": {"MSFT": 0.25, "V": 0.25, "ITX.MC": 0.20, "NESN.SW": 0.15, "O": 0.15}},
    {"id": "graham", "name": "Benjamin Graham (Valor Defensivo)", "profile": "Conservador", "weights": {"7203.T": 0.25, "005930.KS": 0.20, "D05.SI": 0.20, "US10Y": 0.35}},
    {"id": "lynch", "name": "Peter Lynch (GARP Crecimiento Razonable)", "profile": "Agresivo", "weights": {"KNSL": 0.25, "2330.TW": 0.25, "WEGE3.SA": 0.25, "NOVO-B.CO": 0.25}},
    {"id": "greenblatt", "name": "Joel Greenblatt (Fórmula Mágica ROIC/Valor)", "profile": "Moderado-Agresivo", "weights": {"V": 0.30, "ITX.MC": 0.25, "INFY.NS": 0.25, "D05.SI": 0.20}},
    {"id": "klarman", "name": "Seth Klarman (Margen de Seguridad)", "profile": "Conservador-Moderado", "weights": {"MC.PA": 0.25, "0700.HK": 0.20, "XAUUSD": 0.20, "US10Y": 0.35}},
    {"id": "marks", "name": "Howard Marks (Ciclos y Control de Riesgo)", "profile": "Moderado", "weights": {"VWCE.DE": 0.40, "US10Y": 0.35, "O": 0.15, "XAUUSD": 0.10}},
    {"id": "jubilacion_global", "name": "Jubilación Indexada Global (Bogle)", "profile": "Largo plazo / Jubilación", "weights": {"VWCE.DE": 0.70, "US10Y": 0.25, "XAUUSD": 0.05}},
]


def analyze_portfolio_deviations(positions: list[dict[str, Any]], target_weights: dict[str, float] | None = None) -> dict[str, Any]:
    """Bloque 4.4: Analyze portfolio weight, risk/concentration, valuation, and strategy deviations."""
    if not positions:
        return {"status": "empty", "overall_semaforo": "AMARILLO", "deviations": [], "summary": "Añade posiciones para analizar desviaciones."}

    target = target_weights or {p["ticker"]: round(1.0 / len(positions), 4) for p in positions}
    deviations: list[dict[str, Any]] = []

    max_w = max(float(p.get("weight") or 0.0) for p in positions)
    conc_sem = "ROJO" if max_w > 0.35 else ("AMARILLO" if max_w > 0.25 else "VERDE")
    deviations.append({
        "type": "Concentración de cartera",
        "semaforo": conc_sem,
        "actual": f"Peso máximo {max_w * 100:.1f}%",
        "threshold": "Objetivo ≤ 25% por activo",
        "explanation": "Alta concentración en un único activo incrementa el riesgo específico." if conc_sem != "VERDE" else "Diversificación equilibrada.",
    })

    max_drift = 0.0
    for p in positions:
        tk = p["ticker"]
        drift = abs(float(p.get("weight") or 0.0) - float(target.get(tk, 0.0)))
        max_drift = max(max_drift, drift)
    drift_sem = "ROJO" if max_drift > 0.12 else ("AMARILLO" if max_drift > 0.05 else "VERDE")
    deviations.append({
        "type": "Desviación frente a asignación objetivo",
        "semaforo": drift_sem,
        "actual": f"Deriva máxima {max_drift * 100:.1f} pp",
        "threshold": "Banda de tolerancia ±5 pp",
        "explanation": "Conviene evaluar un rebalanceo progresivo." if drift_sem != "VERDE" else "Cartera alineada con tus pesos objetivo.",
    })

    expensive_count = 0
    for p in positions:
        asset = find_catalog_asset(p["ticker"])
        if asset:
            est = estimate_asset_prices(asset)
            if est.get("semaforo") == "ROJO":
                expensive_count += 1
    val_sem = "ROJO" if expensive_count >= 2 else ("AMARILLO" if expensive_count == 1 else "VERDE")
    deviations.append({
        "type": "Desviación de valoración",
        "semaforo": val_sem,
        "actual": f"{expensive_count} activos en zona cara",
        "threshold": "0 activos en zona cara",
        "explanation": "Algunos activos cotizan muy por encima de su valor intrínseco estimado." if expensive_count else "Valoraciones dentro de rangos razonables.",
    })

    overall = "ROJO" if any(d["semaforo"] == "ROJO" for d in deviations) else ("AMARILLO" if any(d["semaforo"] == "AMARILLO" for d in deviations) else "VERDE")
    return {
        "status": "ok",
        "overall_semaforo": overall,
        "deviations": deviations,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }


def compare_assets(symbols: Sequence[str]) -> dict[str, Any]:
    """Bloque 4.6: Side-by-side comparator for up to 5 assets (equities, ETFs, etc.)."""
    picked = []
    for sym in list(symbols)[:5]:
        a = find_catalog_asset(sym)
        if a:
            est = estimate_asset_prices(a)
            picked.append({
                "ticker": a["ticker"],
                "name": a["name"],
                "asset_type": a["asset_type"],
                "country": a["country_name"],
                "currency": a["currency"],
                "price": a["price"],
                "pe_ratio": a.get("pe_ratio"),
                "roic_pct": a.get("roic_pct"),
                "dividend_yield_pct": a.get("dividend_yield_pct"),
                "volatility_pct": a.get("volatility_pct"),
                "beta": a.get("beta"),
                "quality_score": a.get("quality_score"),
                "precio_ideal": est.get("precio_ideal"),
                "semaforo": est.get("semaforo"),
            })
    return {"count": len(picked), "assets": picked}


def simulate_retirement_monte_carlo(
    *,
    initial_capital: float,
    monthly_contribution: float,
    years: int,
    expected_annual_return: float = 0.08,
    annual_volatility: float = 0.15,
    n_sims: int = 1000,
) -> dict[str, Any]:
    """Bloque 4.1: Probabilistic Monte Carlo DCA & retirement wealth projection (P10/P50/P90)."""
    rng = np.random.default_rng(42)
    months = years * 12
    dt = 1.0 / 12.0
    mu = (expected_annual_return - 0.5 * annual_volatility**2) * dt
    sig = annual_volatility * math.sqrt(dt)
    shocks = rng.normal(mu, sig, size=(n_sims, months))
    wealth = np.full(n_sims, initial_capital, dtype=float)
    for m in range(months):
        wealth = wealth * np.exp(shocks[:, m]) + monthly_contribution
    contributed = initial_capital + monthly_contribution * months
    return {
        "years": years,
        "total_contributed": round(contributed, 2),
        "p10_pesimista": round(float(np.percentile(wealth, 10)), 2),
        "p50_mediana": round(float(np.percentile(wealth, 50)), 2),
        "p90_optimista": round(float(np.percentile(wealth, 90)), 2),
        "prob_beat_contributions": round(float(np.mean(wealth > contributed)), 4),
        "disclaimer": "Simulación Monte Carlo estadística; no constituye garantía de capital.",
    }


def estimate_country_tax(country: str, realized_gain: float, dividends: float = 0.0) -> dict[str, Any]:
    """Bloque 4.9: Basic informative capital-gains & dividend tax estimator by country."""
    c = country.upper()
    if c == "ES":
        # Tramos ahorro España (informativo)
        tax = 0.0
        rem = max(0.0, realized_gain + dividends)
        brackets = [(6000, 0.19), (44000, 0.21), (150000, 0.23), (100000, 0.27), (float("inf"), 0.28)]
        for cap, rate in brackets:
            chunk = min(rem, cap)
            tax += chunk * rate
            rem -= chunk
            if rem <= 0:
                break
        note = "Escala orientativa del ahorro en España (19%–28%)."
    elif c == "US":
        tax = max(0.0, realized_gain + dividends) * 0.15
        note = "Estimación orientativa de largo plazo EE. UU. (15% federal)."
    elif c == "DE":
        tax = max(0.0, realized_gain + dividends - 1000.0) * 0.26375
        note = "Abgeltungsteuer orientativa Alemania (26.375%, exención 1.000 €)."
    else:
        tax = max(0.0, realized_gain + dividends) * 0.20
        note = f"Estimación genérica orientativa (20%) para {c}."

    total_income = max(0.0, realized_gain + dividends)
    return {
        "country": c,
        "gross_total": round(total_income, 2),
        "estimated_tax": round(tax, 2),
        "net_after_tax": round(total_income - tax, 2),
        "effective_rate_pct": round((tax / total_income) * 100.0, 2) if total_income > 0 else 0.0,
        "note": note,
        "disclaimer": "Cálculo meramente orientativo; consulta a un asesor fiscal cualificado.",
    }
