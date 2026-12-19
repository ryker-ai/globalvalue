"""GlobalValue v3.1 Conversational AI Assistant (Regla Permanente 4).

Features:
- 10 specialized modes + automatic mode detection from user query & screen context
- Real-time context injection: full user portfolio, viewed asset (live quote, 4-price valuation,
  technical/risk, scoring, thesis), watchlist, deviations, and Horizon geopolitical risk
- Configurable OpenAI-compatible provider (DeepSeek, OpenAI, Groq, Mistral, etc.) via BFF env vars
  with deep quantitative local analyst fallback when no external key is configured
- PII/secret scrubbing before any external call, conversation compaction, RGPD export & erasure
- Non-intrusive footer disclaimer (never repeated inside responses)
"""

from __future__ import annotations

from datetime import datetime, timezone
import os
import re
from typing import Any, Iterator, Optional

import httpx

from services.bff.app.catalog import find_catalog_asset, query_catalog
from services.bff.app.pro_investor import analyze_portfolio_deviations, generate_suggestions
from services.bff.app.realtime import build_live_quote
from services.bff.app.valuation import estimate_asset_prices

AI_FOOTER_DISCLAIMER = (
    "Esta respuesta es informativa y no constituye asesoramiento financiero. "
    "El asistente puede cometer errores; verifica siempre los datos antes de tomar decisiones."
)

AI_MODES: list[str] = [
    "auto",
    "cartera",
    "activo",
    "watchlist",
    "comparador",
    "screener",
    "sugerencias",
    "tesis",
    "desviaciones",
    "libre",
    "explicacion",
    "aprendizaje",
]

_PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL_REDACTED]"),
    (re.compile(r"\b(?:sk|hf|ghp|gho)_[A-Za-z0-9]{12,}\b"), "[SECRET_REDACTED]"),
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "[IBAN_REDACTED]"),
]


def scrub_sensitive_data(text: str) -> str:
    """Ensure no PII, emails, IBANs, or API secrets are ever sent to external AI providers."""
    cleaned = text
    for pattern, repl in _PII_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def detect_ai_mode(question: str, requested_mode: str = "auto", viewed_symbol: Optional[str] = None) -> str:
    if requested_mode and requested_mode != "auto" and requested_mode in AI_MODES:
        return requested_mode
    q = question.lower()
    if any(w in q for w in ("aprender", "aprendizaje", "estrategia", "batir el mercado", "buffett", "graham", "munger", "value trap", "sesgo")):
        return "aprendizaje"
    if any(w in q for w in ("desviacion", "desviación", "rebalance", "concentracion", "concentración")):
        return "desviaciones"
    if any(w in q for w in ("cartera", "portfolio", "posiciones", "mis acciones", "vendo", "compro")):
        return "cartera"
    if any(w in q for w in ("tesis", "catalizador", "invalida")):
        return "tesis"
    if any(w in q for w in ("compar", " vs ", "frente a", "mejor entre")):
        return "comparador"
    if any(w in q for w in ("sugerencia", "oportunidad", "ideas", "baratas", "small-cap", "emergentes")):
        return "sugerencias"
    if any(w in q for w in ("watchlist", "favoritos")):
        return "watchlist"
    if any(w in q for w in ("screener", "filtrar", "filtro")):
        return "screener"
    if any(w in q for w in ("qué es", "que es", "explica", "cómo se calcula", "como se calcula", "wacc", "sharpe", "cvar")):
        return "explicacion"
    if viewed_symbol:
        return "activo"
    return "libre"


def compact_history(history: list[dict[str, str]], max_turns: int = 8) -> list[dict[str, str]]:
    """Compact long conversations keeping a concise summary + most recent turns."""
    if len(history) <= max_turns:
        return history
    older = history[:-max_turns]
    recent = history[-max_turns:]
    summary = f"Resumen de {len(older)} mensajes previos sobre análisis de cartera y activos."
    return [{"role": "system", "content": summary}] + recent


def build_realtime_context(
    *,
    positions: list[dict[str, Any]],
    watchlist: list[dict[str, Any]],
    viewed_symbol: Optional[str] = None,
    compare_symbols: Optional[list[str]] = None,
    screen_name: str = "inicio",
) -> dict[str, Any]:
    """Assemble live portfolio, viewed asset, deviations, and market context for the AI."""
    total_val = sum(float(p.get("shares", 0)) * float(p.get("avg_cost", 0)) for p in positions) or 1.0
    enriched_pos = [
        {
            "ticker": p["ticker"],
            "shares": p["shares"],
            "avg_cost": p["avg_cost"],
            "weight": round((float(p["shares"]) * float(p["avg_cost"])) / total_val, 4),
        }
        for p in positions
    ]
    deviations = analyze_portfolio_deviations(enriched_pos)

    viewed_data: Optional[dict[str, Any]] = None
    if viewed_symbol:
        asset = find_catalog_asset(viewed_symbol)
        if asset:
            viewed_data = {
                "asset": asset,
                "live_quote": build_live_quote(asset["ticker"]),
                "valuation_4_prices": estimate_asset_prices(asset),
            }

    return {
        "screen": screen_name,
        "portfolio": {
            "positions_count": len(enriched_pos),
            "estimated_cost_basis": round(total_val, 2),
            "positions": enriched_pos,
            "deviations": deviations,
        },
        "watchlist": [w["ticker"] for w in watchlist],
        "viewed_asset": viewed_data,
        "compare_symbols": compare_symbols or [],
        "sources_used": ["Catálogo GlobalValue", "Valoración 4 Precios", "Motor Tiempo Real", "SQLite Cartera Local"],
    }


def _try_external_llm(system_prompt: str, user_prompt: str) -> Optional[tuple[str, str]]:
    """Call configured OpenAI-compatible provider (DeepSeek, OpenAI, Groq, Mistral) if API key exists."""
    provider_configs = [
        ("DEEPSEEK_API_KEY", "https://api.deepseek.com/v1/chat/completions", "deepseek-chat", "DeepSeek"),
        ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions", "gpt-4o-mini", "OpenAI"),
        ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile", "Groq"),
        ("MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest", "Mistral"),
    ]
    custom_base = os.getenv("AI_BASE_URL")
    custom_model = os.getenv("AI_MODEL")
    for env_key, default_url, default_model, provider_name in provider_configs:
        api_key = os.getenv(env_key)
        if not api_key:
            continue
        url = custom_base or default_url
        model = custom_model or default_model
        try:
            resp = httpx.post(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "temperature": 0.3,
                    "messages": [
                        {"role": "system", "content": scrub_sensitive_data(system_prompt)},
                        {"role": "user", "content": scrub_sensitive_data(user_prompt)},
                    ],
                },
                timeout=12.0,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return text.strip(), f"{provider_name} ({model})"
        except Exception:
            continue
    return None


def _local_quantitative_analyst(question: str, mode: str, ctx: dict[str, Any]) -> tuple[str, list[str]]:
    """Direct, data-grounded quantitative analyst response when no external LLM key is active."""
    port = ctx["portfolio"]
    viewed = ctx.get("viewed_asset")
    follow_ups: list[str] = []

    if mode == "activo" and viewed:
        a = viewed["asset"]
        q = viewed["live_quote"]
        v = viewed["valuation_4_prices"]
        answer = (
            f"**Análisis directo de {a['ticker']} ({a['name']}) — {a['country_name']} ({a['asset_type']})**\n"
            f"- **Cotización actual**: {q['price']} {q['currency']} ({q['change_pct']:+.2f}%, {q['market_label']}).\n"
            f"- **Estimación de 4 precios ({v.get('semaforo', 'N/A')})**: "
            f"Bueno {v.get('precio_bueno')} · Ideal {v.get('precio_ideal')} · Regular {v.get('precio_regular')} · Caro {v.get('precio_caro')} {q['currency']}.\n"
            f"- **Calidad y riesgo**: Scoring calidad {a.get('quality_score')}/100, ROIC {a.get('roic_pct', 'N/A')}%, "
            f"Beta {a.get('beta')}, Volatilidad {a.get('volatility_pct')}%.\n"
            f"- **Conclusión concreta**: {v.get('explicacion_llana', 'Sin datos suficientes para valoración puntual.')}"
        )
        follow_ups = [
            f"¿Cómo cambia el precio ideal de {a['ticker']} si subo el WACC al 11%?",
            f"¿Qué activos parecidos a {a['ticker']} cotizan más baratos?",
            f"¿Cómo encaja {a['ticker']} en mi cartera actual?",
        ]
    elif mode in ("cartera", "desviaciones"):
        devs = port["deviations"]
        pos_str = ", ".join(f"{p['ticker']} ({p['weight'] * 100:.1f}%)" for p in port["positions"][:6]) or "sin posiciones"
        dev_lines = "\n".join(f"- **{d['type']}** [{d['semaforo']}]: {d['actual']} — {d['explanation']}" for d in devs.get("deviations", []))
        answer = (
            f"**Diagnóstico directo de tu cartera ({port['positions_count']} posiciones · base ~${port['estimated_cost_basis']:,.0f})**\n"
            f"- **Composición**: {pos_str}.\n"
            f"- **Semáforo global de desviaciones**: {devs.get('overall_semaforo')}.\n"
            f"{dev_lines}\n"
            f"- **Acción técnica sugerida**: revisa los activos con mayor peso o en zona ROJA y evalúa rebalanceo con `HRP` o `Min CVaR`."
        )
        follow_ups = [
            "¿Qué pasaría si reduzco mi mayor posición al 20% y añado un ETF global (VWCE.DE)?",
            "¿Cuál es mi exposición a recesión o subida de tipos?",
            "Compara mi cartera con la cartera modelo de Warren Buffett.",
        ]
    elif mode == "sugerencias":
        sug = generate_suggestions("quality_descuento")
        cat = sug["categories"][0]
        top = ", ".join(f"{it['ticker']} ({it['semaforo_precio']}, ideal {it['precio_ideal']})" for it in cat["items"][:4])
        answer = (
            f"**Oportunidades destacadas en '{cat['category_label']}'**:\n"
            f"- Candidatos actuales: {top or 'sin candidatos en este filtro'}.\n"
            f"- Cada candidato ha sido evaluado por calidad, ROIC, margen de seguridad y riesgo."
        )
        follow_ups = [
            "Muéstrame oportunidades en Dividendo sostenible o Emergentes.",
            "Compara las dos primeras opciones lado a lado.",
        ]
    elif mode == "explicacion":
        answer = (
            "**Explicación técnica directa**:\n"
            "- **Precio Ideal**: valor intrínseco estimado combinando DCF (35%), múltiplos comparables (30%), Gordon (20%) y Graham (15%), ajustado por calidad y beta.\n"
            "- **Precio Bueno**: aplica tu margen de seguridad (por defecto 20%) por debajo del Ideal para protegerte frente a errores de estimación.\n"
            "- **WACC**: coste medio ponderado del capital; subir el WACC exige mayor rentabilidad y reduce el valor presente estimado."
        )
        follow_ups = ["¿Cómo se valora un ETF frente a una acción individual?"]
    elif mode == "aprendizaje":
        answer = (
            "**Modo Aprendizaje — Estrategias probadas para batir el mercado (R18)**:\n"
            "- **Calidad + Margen de Seguridad (Buffett/Graham)**: evidencia AQR ('Buffett's Alpha', 2018) y Fama-French muestra que combinar ROIC > 15%, baja deuda y disciplina de precio mejora el Sharpe a plazos > 10 años.\n"
            "- **Evitar errores costosos**: las *Value Traps* (P/E bajo con FCF cayendo) y el *churning* (rotación excesiva, Barber & Odean 2000) son las principales causas de quedar por debajo del índice.\n"
            "- **Aplicación a tu cartera**: revisa en la pestaña *Aprende* el diagnóstico de sesgos y la comparativa frente a S&P 500, Buffett y Graham."
        )
        follow_ups = [
            "¿Qué cambiaría Warren Buffett o Benjamin Graham en mi cartera actual?",
            "Explícame cómo detectar una trampa de valor (Value Trap) antes de comprar.",
            "¿Qué estrategia habría funcionado mejor en mi cartera: Quality, Dividend Growers o MSCI World?",
        ]
    else:
        top_assets = query_catalog(sort_by="quality_score")[:3]
        names = ", ".join(f"{a['ticker']} ({a['quality_score']}/100)" for a in top_assets)
        answer = (
            f"**Respuesta con contexto GlobalValue ({mode})**:\n"
            f"He revisado tu consulta («{question[:120]}») con tu cartera ({port['positions_count']} posiciones) "
            f"y el catálogo global (top calidad actual: {names}).\n"
            f"Si me indicas un ticker concreto (ej. `MSFT`, `ITX.MC`, `VWCE.DE`) o me pides simular un cambio en tu cartera, "
            f"te doy el cálculo exacto de impacto, valoración de 4 precios y riesgos."
        )
        follow_ups = [
            "Analiza mi cartera completa y sus desviaciones.",
            "Evalúa MSFT frente a VWCE.DE en valoración y riesgo.",
        ]
    return answer, follow_ups


def answer_user_question(
    *,
    question: str,
    mode: str,
    context: dict[str, Any],
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Generate a direct, data-backed AI answer with mode detection, provider routing & fallback."""
    resolved_mode = detect_ai_mode(
        question,
        requested_mode=mode,
        viewed_symbol=(context.get("viewed_asset") or {}).get("asset", {}).get("ticker"),
    )
    compacted = compact_history(history or [])
    system_prompt = (
        "Eres el analista cuantitativo senior de GlobalValue. Responde de forma directa, técnica, "
        "concreta y accionable usando exclusivamente el contexto real proporcionado. "
        "No rechaces preguntas legítimas de inversión ni repitas avisos legales en el cuerpo."
    )
    user_prompt = f"Modo: {resolved_mode}\nContexto JSON: {context}\nHistorial: {compacted}\nPregunta: {question}"

    ext = _try_external_llm(system_prompt, user_prompt)
    if ext is not None:
        answer_text, provider = ext
        follow_ups = ["¿Quieres profundizar en las hipótesis de valoración o simular un rebalanceo?"]
    else:
        answer_text, provider = _local_quantitative_analyst(question, resolved_mode, context)[0], "GlobalValue Quantitative Analyst (local)"
        _, follow_ups = _local_quantitative_analyst(question, resolved_mode, context)

    return {
        "mode": resolved_mode,
        "provider": provider,
        "is_ai_response": True,
        "answer": answer_text,
        "follow_up_questions": follow_ups,
        "sources_used": context.get("sources_used", []),
        "history_compacted": len(history or []) > 8,
        "footer_disclaimer": AI_FOOTER_DISCLAIMER,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def stream_answer_chunks(answer_text: str) -> Iterator[str]:
    """Yield SSE chunks for real-time streaming response rendering."""
    words = answer_text.split(" ")
    for i in range(0, len(words), 6):
        chunk = " ".join(words[i : i + 6])
        yield f"data: {chunk}\n\n"
    yield "data: [DONE]\n\n"
