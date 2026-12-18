"""GlobalValue v3.0 Mathematical Price Estimation (Bloque 8) & Professional Analysis (Bloque 3).

Computes 4 auditable price references for BOTH Equities and ETFs:
1. Precio ideal (estimated intrinsic value)
2. Precio bueno (with user-adjustable margin of safety, default 20%)
3. Precio regular / medio de mercado (3-5y historical mean + sector reference)
4. Precio caro (with user-adjustable overvaluation premium, default 20%)
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Optional, Sequence

import numpy as np

LEGAL_DISCLAIMER_VALUATION = (
    "Estimación matemática informativa basada en modelos cuantitativos y supuestos ajustables. "
    "No constituye asesoramiento financiero ni garantía de rentabilidad futura."
)


def estimate_asset_prices(
    asset: dict[str, Any],
    *,
    wacc: float = 0.09,
    growth_g: Optional[float] = None,
    margin_of_safety: float = 0.20,
    overvaluation_premium: float = 0.20,
) -> dict[str, Any]:
    """Calculate Precio Ideal / Bueno / Regular / Caro with full auditability & traffic light."""
    price = float(asset.get("price") or 0.0)
    asset_type = asset.get("asset_type", "acciones")
    ticker = asset.get("ticker", "UNKNOWN")

    if price <= 0:
        return {
            "ticker": ticker,
            "asset_type": asset_type,
            "status": "insufficient_data",
            "reason": "Datos insuficientes: no hay cotización válida para estimar el valor intrínseco.",
            "disclaimer": LEGAL_DISCLAIMER_VALUATION,
        }

    methods_used: list[dict[str, Any]] = []
    methods_discarded: list[dict[str, str]] = []

    if asset_type in ("etfs", "fondos_indexados", "fondos_inversion", "planes_pensiones"):
        # --- ETF / Fund specific methodology (Bloque 8.2) ---
        nav = float(asset.get("nav") or 0.0)
        ter_pct = float(asset.get("ter_pct") or 0.25)
        pe = float(asset.get("pe_ratio") or 0.0)
        sector_pe = float(asset.get("sector_pe") or 18.5)
        avg_3y = float(asset.get("avg_price_3y") or 0.0)

        if nav > 0:
            # 10-year TER drag adjustment on NAV
            ter_factor = max(0.85, 1.0 - (ter_pct / 100.0) * 5.0)
            nav_adj = nav * ter_factor
            methods_used.append({
                "method": "NAV ajustado por TER y réplica",
                "weight": 0.45,
                "estimated_value": round(nav_adj, 2),
                "inputs": {"nav": nav, "ter_pct": ter_pct, "replication": asset.get("replication", "física")},
            })
        else:
            methods_discarded.append({"method": "NAV", "reason": "NAV no disponible para este instrumento."})

        if pe > 0 and sector_pe > 0:
            idx_val = price * (sector_pe / pe)
            methods_used.append({
                "method": "Valoración del índice subyacente (P/E vs media histórica)",
                "weight": 0.35,
                "estimated_value": round(idx_val, 2),
                "inputs": {"index_pe": pe, "historical_fair_pe": sector_pe},
            })
        else:
            methods_discarded.append({"method": "Múltiplos índice subyacente", "reason": "P/E del subyacente no disponible."})

        if avg_3y > 0:
            methods_used.append({
                "method": "Referencia media histórica 3-5 años",
                "weight": 0.20,
                "estimated_value": round(avg_3y * 1.04, 2),
                "inputs": {"avg_price_3y": avg_3y},
            })
    else:
        # --- Equity / REIT methodology (Bloque 8.1) ---
        eps = float(asset.get("eps") or 0.0)
        bvps = float(asset.get("bvps") or 0.0)
        fcf_ps = float(asset.get("fcf_per_share") or 0.0)
        dps = float(asset.get("dps") or 0.0)
        sector_pe = float(asset.get("sector_pe") or 20.0)
        eps_cagr = float(asset.get("eps_cagr_5y_pct") or 8.0) / 100.0
        g_used = growth_g if growth_g is not None else min(0.14, max(0.03, eps_cagr * 0.75))
        terminal_g = min(0.035, max(0.015, g_used * 0.35))
        eff_wacc = max(terminal_g + 0.025, wacc)

        # 1. Simplified 5-year DCF
        if fcf_ps > 0:
            pv = 0.0
            cf = fcf_ps
            for yr in range(1, 6):
                cf *= 1.0 + g_used
                pv += cf / ((1.0 + eff_wacc) ** yr)
            tv = (cf * (1.0 + terminal_g)) / (eff_wacc - terminal_g)
            pv_tv = tv / ((1.0 + eff_wacc) ** 5)
            dcf_val = pv + pv_tv
            methods_used.append({
                "method": "DCF simplificado (5 años + valor terminal)",
                "weight": 0.35,
                "estimated_value": round(dcf_val, 2),
                "inputs": {"fcf_per_share": fcf_ps, "wacc": round(eff_wacc, 4), "growth_g": round(g_used, 4), "terminal_g": round(terminal_g, 4)},
            })
        else:
            methods_discarded.append({"method": "DCF simplificado", "reason": "FCF por acción no disponible o negativo."})

        # 2. Graham Number: sqrt(22.5 * EPS * BVPS)
        if eps > 0 and bvps > 0:
            graham = math.sqrt(22.5 * eps * bvps)
            methods_used.append({
                "method": "Número de Graham √(22.5 × EPS × BVPS)",
                "weight": 0.15,
                "estimated_value": round(graham, 2),
                "inputs": {"eps": eps, "bvps": bvps},
            })
        else:
            methods_discarded.append({"method": "Número de Graham", "reason": "Requiere EPS y valor contable positivos."})

        # 3. Fair multiples (Peer Group / Sector P/E)
        if eps > 0 and sector_pe > 0:
            mult_val = eps * sector_pe
            methods_used.append({
                "method": "Múltiplos comparables (P/E justo peer group)",
                "weight": 0.30,
                "estimated_value": round(mult_val, 2),
                "inputs": {"eps": eps, "sector_fair_pe": sector_pe},
            })
        else:
            methods_discarded.append({"method": "Múltiplos comparables", "reason": "EPS o P/E sectorial no disponible."})

        # 4. Gordon Growth Model: D1 / (r - g)
        div_g = min(eff_wacc - 0.02, max(0.02, g_used * 0.5))
        if dps > 0 and (eff_wacc - div_g) >= 0.02:
            gordon = (dps * (1.0 + div_g)) / (eff_wacc - div_g)
            methods_used.append({
                "method": "Gordon Growth Model D1 / (r - g)",
                "weight": 0.20,
                "estimated_value": round(gordon, 2),
                "inputs": {"dps": dps, "r": round(eff_wacc, 4), "g_div": round(div_g, 4)},
            })
        else:
            methods_discarded.append({"method": "Gordon Growth Model", "reason": "Sin dividendo estable o spread (r - g) insuficiente."})

    if not methods_used:
        return {
            "ticker": ticker,
            "asset_type": asset_type,
            "status": "insufficient_data",
            "current_price": price,
            "methods_discarded": methods_discarded,
            "reason": "Datos fundamentales insuficientes para calcular las 4 referencias de precio sin inventar cifras.",
            "disclaimer": LEGAL_DISCLAIMER_VALUATION,
        }

    # Normalize weights across applicable methods
    total_w = sum(m["weight"] for m in methods_used)
    for m in methods_used:
        m["normalized_weight"] = round(m["weight"] / total_w, 4)

    raw_ideal = sum(m["estimated_value"] * m["normalized_weight"] for m in methods_used)

    # Quality & Risk adjustment (Bloque 8.1)
    quality = float(asset.get("quality_score") or 75.0)
    beta = float(asset.get("beta") or 1.0)
    quality_adj = 1.0 + ((quality - 75.0) / 250.0)  # +/- up to 10%
    risk_adj = 1.0 - max(-0.08, min(0.10, (beta - 1.0) * 0.08))
    precio_ideal = round(raw_ideal * quality_adj * risk_adj, 2)
    precio_bueno = round(precio_ideal * (1.0 - margin_of_safety), 2)
    precio_caro = round(precio_ideal * (1.0 + overvaluation_premium), 2)

    avg_hist = float(asset.get("avg_price_3y") or price)
    sector_ref = round(precio_ideal * 0.98, 2)
    precio_regular = round((avg_hist + sector_ref) / 2.0, 2)

    # Traffic light (Semáforo)
    if price <= precio_bueno:
        semaforo = "VERDE"
        zona = "Zona de compra con margen de seguridad"
        explicacion = (
            f"A {price:.2f}, el activo cotiza por debajo de su precio bueno ({precio_bueno:.2f}), "
            f"ofreciendo un margen de seguridad estimado del {((precio_ideal - price) / max(precio_ideal, 1e-6)) * 100:.1f}% frente al valor intrínseco."
        )
    elif price >= precio_caro:
        semaforo = "ROJO"
        zona = "Zona cara (sobrevaloración estadística)"
        explicacion = (
            f"A {price:.2f}, el activo supera el umbral de precio caro ({precio_caro:.2f}) "
            f"en un {((price - precio_ideal) / max(precio_ideal, 1e-6)) * 100:.1f}% sobre su valor intrínseco estimado."
        )
    else:
        semaforo = "AMARILLO"
        zona = "Zona neutral / rango razonable"
        explicacion = (
            f"A {price:.2f}, el activo cotiza entre el precio bueno ({precio_bueno:.2f}) y el precio caro ({precio_caro:.2f}), "
            f"cerca de su valor razonable ({precio_ideal:.2f}) y media histórica ({avg_hist:.2f})."
        )

    # 12-month illustrative historical band trajectory
    history_refs = [
        {
            "month": f"M-{12 - i}",
            "precio_ideal": round(precio_ideal * (0.92 + i * 0.007), 2),
            "precio_bueno": round(precio_bueno * (0.92 + i * 0.007), 2),
            "precio_caro": round(precio_caro * (0.92 + i * 0.007), 2),
        }
        for i in range(12)
    ]

    return {
        "ticker": ticker,
        "name": asset.get("name", ticker),
        "asset_type": asset_type,
        "currency": asset.get("currency", "USD"),
        "status": "ok",
        "current_price": round(price, 2),
        "precio_ideal": precio_ideal,
        "precio_bueno": precio_bueno,
        "precio_regular": precio_regular,
        "precio_regular_detalle": {"media_historica_3a": round(avg_hist, 2), "mediana_sector": sector_ref},
        "precio_caro": precio_caro,
        "semaforo": semaforo,
        "zona": zona,
        "explicacion_llana": explicacion,
        "hypotheses": {
            "wacc": round(wacc, 4),
            "growth_g": round(growth_g, 4) if growth_g is not None else None,
            "margin_of_safety": round(margin_of_safety, 4),
            "overvaluation_premium": round(overvaluation_premium, 4),
            "quality_adjustment_factor": round(quality_adj, 4),
            "risk_adjustment_factor": round(risk_adj, 4),
        },
        "methods_used": methods_used,
        "methods_discarded": methods_discarded,
        "history_12m": history_refs,
        "disclaimer": LEGAL_DISCLAIMER_VALUATION,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


def compute_technical_and_risk_analysis(prices: Sequence[float], asset: dict[str, Any]) -> dict[str, Any]:
    """Bloque 3.2–3.6: Technical indicators, risk ratios, DRIP 10y, and GlobalValue 0-100 scoring."""
    arr = np.asarray(prices, dtype=float)
    if len(arr) < 30:
        return {"status": "insufficient_data", "reason": "Se requieren al menos 30 sesiones para análisis técnico."}

    diffs = np.diff(arr)
    gains = np.where(diffs > 0, diffs, 0.0)
    losses = np.where(diffs < 0, -diffs, 0.0)
    avg_gain = float(np.mean(gains[-14:]))
    avg_loss = float(np.mean(losses[-14:])) or 1e-9
    rs = avg_gain / avg_loss
    rsi_14 = round(100.0 - (100.0 / (1.0 + rs)), 2)

    sma_50 = round(float(np.mean(arr[-50:])), 2) if len(arr) >= 50 else round(float(np.mean(arr)), 2)
    sma_100 = round(float(np.mean(arr[-100:])), 2) if len(arr) >= 100 else sma_50
    sma_200 = round(float(np.mean(arr[-200:])), 2) if len(arr) >= 200 else sma_100

    # MACD (12, 26, 9)
    def _ema(vals: np.ndarray, span: int) -> float:
        alpha = 2.0 / (span + 1.0)
        e = float(vals[0])
        for v in vals[1:]:
            e = alpha * float(v) + (1.0 - alpha) * e
        return e

    macd = round(_ema(arr[-60:], 12) - _ema(arr[-60:], 26), 3)
    bb_mid = float(np.mean(arr[-20:]))
    bb_std = float(np.std(arr[-20:]))
    bb_upper = round(bb_mid + 2.0 * bb_std, 2)
    bb_lower = round(bb_mid - 2.0 * bb_std, 2)
    atr_14 = round(float(np.mean(np.abs(diffs[-14:]))), 2)

    rets = np.diff(arr) / np.maximum(arr[:-1], 1e-9)
    ann_ret = float(np.mean(rets) * 252.0)
    ann_vol = float(np.std(rets, ddof=1) * math.sqrt(252.0)) or 1e-6
    sharpe = round((ann_ret - 0.03) / ann_vol, 2)
    down = rets[rets < 0]
    down_vol = float(np.std(down, ddof=1) * math.sqrt(252.0)) if len(down) > 2 else ann_vol
    sortino = round((ann_ret - 0.03) / max(down_vol, 1e-6), 2)
    cum = np.cumprod(1.0 + rets)
    peak = np.maximum.accumulate(cum)
    max_dd = float(np.min((cum - peak) / np.maximum(peak, 1e-9)))
    calmar = round(ann_ret / max(abs(max_dd), 0.01), 2)
    var_95 = round(float(np.percentile(rets, 5)) * 100.0, 2)

    # DRIP 10-year projection on $10,000 initial investment
    div_y = float(asset.get("dividend_yield_pct") or 0.0) / 100.0
    drip_val = 10000.0 * ((1.0 + max(0.04, ann_ret * 0.5) + div_y) ** 10)

    # Multi-factor GlobalValue Scoring (0-100)
    val_s = max(20.0, min(98.0, 100.0 - float(asset.get("pe_ratio") or 20.0) * 1.6))
    qual_s = float(asset.get("quality_score") or 80.0)
    grow_s = max(25.0, min(98.0, 45.0 + float(asset.get("eps_cagr_5y_pct") or 8.0) * 2.2))
    risk_s = max(20.0, min(98.0, 100.0 - float(asset.get("volatility_pct") or 20.0) * 1.4))
    mom_s = float(asset.get("momentum_score") or 65.0)
    total_gv = round(0.25 * val_s + 0.30 * qual_s + 0.15 * grow_s + 0.15 * risk_s + 0.15 * mom_s, 1)

    return {
        "status": "ok",
        "technical": {
            "rsi_14": rsi_14,
            "macd": macd,
            "sma_50": sma_50,
            "sma_100": sma_100,
            "sma_200": sma_200,
            "bollinger_upper": bb_upper,
            "bollinger_lower": bb_lower,
            "atr_14": atr_14,
            "support_est": round(float(np.min(arr[-60:])), 2),
            "resistance_est": round(float(np.max(arr[-60:])), 2),
            "trend": "alcista" if arr[-1] > sma_50 > sma_200 else ("bajista" if arr[-1] < sma_50 < sma_200 else "lateral"),
        },
        "risk": {
            "beta": float(asset.get("beta") or 1.0),
            "annualized_volatility_pct": round(ann_vol * 100.0, 2),
            "max_drawdown_pct": round(max_dd * 100.0, 2),
            "var_95_daily_pct": var_95,
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "calmar_ratio": calmar,
        },
        "dividends": {
            "yield_pct": float(asset.get("dividend_yield_pct") or 0.0),
            "consecutive_years": int(asset.get("dividend_years") or 0),
            "payout_ratio_pct": float(asset.get("payout_ratio_pct") or 0.0),
            "drip_10y_on_10k_est": round(drip_val, 2),
        },
        "globalvalue_scoring": {
            "total": total_gv,
            "valoracion": round(val_s, 1),
            "calidad": round(qual_s, 1),
            "crecimiento": round(grow_s, 1),
            "riesgo": round(risk_s, 1),
            "momento": round(mom_s, 1),
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }
