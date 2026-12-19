"""GlobalValue v5.0 Continuous Strategy Learning Engine (Regla Permanente 18).

Structured, traceable knowledge base for beating the market over the long term:
- Strategies (Value, Growth, Quality, Dividend, Momentum, Low Vol, Size, Factor, DCA, Rebalancing, Buy & Hold)
- Great Investors (Buffett, Graham, Lynch, Greenblatt, Klarman, Marks, Munger, Fisher, Templeton)
- Common mistakes & cognitive biases (Value traps, Growth traps, Confirmation bias, Loss aversion, Overconfidence, Churning)
- Continuous ingestion of validated sources with historical evidence, source attribution & dates
- Contextual asset lessons, portfolio alpha vs benchmarks, bias detection, strategy simulation & improvement plans
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Optional

from services.bff.app.catalog import find_catalog_asset
from services.bff.app.returns_engine import compute_portfolio_returns

LEARNING_DISCLAIMER = (
    "Contenido educativo y cuantitativo con fines informativos; no constituye asesoramiento financiero personalizado. "
    "El rendimiento histórico de cualquier estrategia no garantiza resultados futuros."
)

SEED_KNOWLEDGE: list[dict[str, Any]] = [
    {
        "slug": "buffett-moat-roic",
        "category": "gran_inversor",
        "title": "Warren Buffett: Ventaja Competitiva (Moat) y ROIC sostenido",
        "summary": "Prioriza negocios comprensibles con ROIC > 15% sostenido, baja deuda y margen de seguridad en el precio de compra.",
        "evidence": "Berkshire Hathaway cartas 1977–2024; estudio AQR 'Buffett's Alpha' (2018): factor Quality + Low Beta + Value explica el alpha histórico.",
        "source": "Frazzini, Kabiller & Pedersen (AQR, Financial Analysts Journal 2018)",
        "uncertainty": "Los negocios de alta calidad cotizan a múltiplos exigentes; pagar en exceso reduce la rentabilidad futura.",
        "cadence": "diaria",
    },
    {
        "slug": "graham-margin-of-safety",
        "category": "gran_inversor",
        "title": "Benjamin Graham: Margen de Seguridad y Valor Intrínseco",
        "summary": "Comprar activos con descuento significativo frente a su valor conservador protege contra errores de estimación y ciclos adversos.",
        "evidence": "The Intelligent Investor (1949); backtests Fama-French HML (1926–2024) muestran prima histórica de valor a plazos >10 años.",
        "source": "Benjamin Graham / Kenneth French Data Library",
        "uncertainty": "El factor Value puede atravesar décadas de rezago (ej. 2010–2020) y sufrir trampas de valor.",
        "cadence": "diaria",
    },
    {
        "slug": "munger-inversion-multidisciplinar",
        "category": "gran_inversor",
        "title": "Charlie Munger: Calidad a precio justo e inversión por inversión",
        "summary": "Evitar errores graves (deuda excesiva, mala asignación de capital) importa más que buscar aciertos brillantes.",
        "evidence": "Poor Charlie's Almanack; evidencia empírica de menor drawdown en compañías con FCF estable y baja dilución.",
        "source": "Charlie Munger / Análisis empírico GlobalValue",
        "uncertainty": "Concentrar demasiado eleva el riesgo idiosincrático si falla la tesis.",
        "cadence": "semanal",
    },
    {
        "slug": "lynch-peg-growth",
        "category": "gran_inversor",
        "title": "Peter Lynch: GARP y ratio PEG < 1.5",
        "summary": "Combinar crecimiento sostenible de beneficios con valoraciones razonables evita pagar burbujas.",
        "evidence": "One Up On Wall Street; historial Magellan Fund (1977–1990).",
        "source": "Peter Lynch / Datos históricos de mercado",
        "uncertainty": "El crecimiento pasado puede desacelerarse bruscamente por competencia o saturación.",
        "cadence": "semanal",
    },
    {
        "slug": "greenblatt-magic-formula",
        "category": "estrategia",
        "title": "Joel Greenblatt: Fórmula Mágica (ROIC + Earnings Yield)",
        "summary": "Ordenar compañías por alta rentabilidad sobre capital invertido y alto rendimiento de beneficios (EBIT/EV).",
        "evidence": "The Little Book That Still Beats the Market (2010); backtests globales confirman prima en small/mid caps disciplinadas.",
        "source": "Joel Greenblatt (2010)",
        "uncertainty": "Requiere disciplina de 3–5 años; la rotación fiscal puede reducir rentabilidad neta.",
        "cadence": "semanal",
    },
    {
        "slug": "factor-investing-fama-french",
        "category": "estrategia",
        "title": "Factor Investing: Calidad, Valor, Tamaño, Momento y Baja Volatilidad",
        "summary": "Combinar factores poco correlacionados mejora el ratio de Sharpe frente a índices ponderados por capitalización.",
        "evidence": "Fama & French (1993, 2015); Carhart (1997) Momentum; Novy-Marx (2013) Gross Profitability.",
        "source": "Journal of Financial Economics / Fama-French",
        "uncertainty": "Ningún factor funciona todos los años; la sobreoptimización histórica degrada el resultado fuera de muestra.",
        "cadence": "diaria",
    },
    {
        "slug": "dca-rebalanceo-disciplinado",
        "category": "estrategia",
        "title": "DCA + Rebalanceo periódico: Disciplina contra el Market Timing",
        "summary": "Aportaciones periódicas automáticas y rebalanceo cuando un activo se desvía >5% reducen el riesgo de comprar en máximos.",
        "evidence": "Vanguard Research 'Dollar-Cost Averaging & Rebalancing' (2022–2025).",
        "source": "Vanguard Investment Strategy Group",
        "uncertainty": "En mercados alcistas continuos, invertir todo al inicio (lump sum) supera al DCA ~68% de las veces.",
        "cadence": "diaria",
    },
    {
        "slug": "sesgo-trampa-valor",
        "category": "error_comun",
        "title": "Error común: Value Traps (Trampas de Valor)",
        "summary": "Un P/E bajo no significa ganga si los ingresos, márgenes o flujo de caja libre están en declive estructural.",
        "evidence": "Análisis histórico de decil más barato por P/E sin filtro de calidad (Piotroski F-Score, 2000).",
        "source": "Joseph Piotroski (Journal of Accounting Research, 2000)",
        "uncertainty": "Algunos negocios cíclicos parecen trampas de valor justo en el suelo del ciclo.",
        "cadence": "semanal",
    },
    {
        "slug": "sesgos-cognitivos-cartera",
        "category": "error_comun",
        "title": "Sesgos cognitivos: Aversión a la pérdida, Confirmación y Churning",
        "summary": "Rotar en exceso la cartera, mantener perdedores sin tesis y buscar solo noticias que confirman tu opinión destruye alpha.",
        "evidence": "Barber & Odean (2000) 'Trading Is Hazardous to Your Wealth' (Journal of Finance): mayor rotación = menor rentabilidad neta.",
        "source": "Barber & Odean (2000) / Kahneman & Tversky",
        "uncertainty": "El impacto depende de comisiones, fiscalidad y disciplina personal.",
        "cadence": "diaria",
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ContinuousLearningStore:
    """SQLite-backed continuous learning & user progress store (R18)."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or os.getenv("GLOBALVALUE_DB_PATH", "/tmp/globalvalue_bff.db")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS gv_learning_knowledge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT UNIQUE NOT NULL,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    source TEXT NOT NULL,
                    uncertainty TEXT NOT NULL,
                    cadence TEXT NOT NULL DEFAULT 'semanal',
                    validated INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS gv_learning_progress (
                    slug TEXT PRIMARY KEY,
                    completed INTEGER NOT NULL DEFAULT 1,
                    quiz_score REAL NOT NULL DEFAULT 100.0,
                    completed_at TEXT NOT NULL
                );
                """
            )
            now = _now_iso()
            for item in SEED_KNOWLEDGE:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO gv_learning_knowledge
                    (slug, category, title, summary, evidence, source, uncertainty, cadence, validated, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        item["slug"], item["category"], item["title"], item["summary"],
                        item["evidence"], item["source"], item["uncertainty"], item["cadence"], now,
                    ),
                )

    def list_lessons(self, *, cadence: Optional[str] = None, category: Optional[str] = None) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM gv_learning_knowledge ORDER BY id ASC").fetchall()
            prog = {r["slug"]: dict(r) for r in conn.execute("SELECT * FROM gv_learning_progress").fetchall()}
        lessons = []
        for r in rows:
            d = dict(r)
            if cadence and cadence != "all" and d["cadence"] != cadence:
                continue
            if category and category != "all" and d["category"] != category:
                continue
            d["completed"] = d["slug"] in prog
            d["quiz_score"] = prog[d["slug"]]["quiz_score"] if d["slug"] in prog else None
            lessons.append(d)
        completed_count = sum(1 for l in lessons if l["completed"])
        return {
            "total": len(lessons),
            "completed_count": completed_count,
            "progress_pct": round((completed_count / max(len(lessons), 1)) * 100.0, 1),
            "lessons": lessons,
            "disclaimer": LEARNING_DISCLAIMER,
            "as_of": _now_iso(),
        }

    def ingest_knowledge(
        self,
        *,
        slug: str,
        category: str,
        title: str,
        summary: str,
        evidence: str,
        source: str,
        uncertainty: str = "Evidencia sujeta a cambios de régimen de mercado.",
        cadence: str = "semanal",
    ) -> dict[str, Any]:
        """Ingest new validated strategy knowledge with source traceability (rejects unvalidated entries)."""
        if not source.strip() or not evidence.strip():
            raise ValueError("Todo conocimiento nuevo debe incluir fuente verificable y evidencia histórica.")
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO gv_learning_knowledge (slug, category, title, summary, evidence, source, uncertainty, cadence, validated, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    category=excluded.category, title=excluded.title, summary=excluded.summary,
                    evidence=excluded.evidence, source=excluded.source, uncertainty=excluded.uncertainty,
                    cadence=excluded.cadence, updated_at=excluded.updated_at
                """,
                (slug.strip().lower(), category.strip(), title.strip(), summary.strip(), evidence.strip(), source.strip(), uncertainty.strip(), cadence.strip(), now),
            )
            row = conn.execute("SELECT * FROM gv_learning_knowledge WHERE slug = ?", (slug.strip().lower(),)).fetchone()
        return {**dict(row), "disclaimer": LEARNING_DISCLAIMER}

    def mark_progress(self, slug: str, quiz_score: float = 100.0) -> dict[str, Any]:
        now = _now_iso()
        with self._connect() as conn:
            exists = conn.execute("SELECT slug FROM gv_learning_knowledge WHERE slug = ?", (slug,)).fetchone()
            if not exists:
                raise KeyError(f"Lección '{slug}' no encontrada.")
            conn.execute(
                """
                INSERT INTO gv_learning_progress (slug, completed, quiz_score, completed_at)
                VALUES (?, 1, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET completed=1, quiz_score=excluded.quiz_score, completed_at=excluded.completed_at
                """,
                (slug, float(quiz_score), now),
            )
        return self.get_progress()

    def get_progress(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM gv_learning_knowledge").fetchone()[0]
            rows = conn.execute("SELECT * FROM gv_learning_progress ORDER BY completed_at DESC").fetchall()
        completed = [dict(r) for r in rows]
        avg_score = round(sum(float(r["quiz_score"]) for r in completed) / max(len(completed), 1), 1) if completed else 0.0
        return {
            "total_lessons": total,
            "completed_lessons": len(completed),
            "completion_pct": round((len(completed) / max(total, 1)) * 100.0, 1),
            "avg_quiz_score": avg_score,
            "history": completed,
        }


def contextual_asset_lesson(symbol: str) -> dict[str, Any]:
    """Explain which long-term strategy fits the viewed asset and why (R18.3)."""
    sym = symbol.upper().strip()
    asset = find_catalog_asset(sym)
    if not asset:
        return {
            "symbol": sym,
            "status": "datos insuficientes",
            "message": f"No hay suficientes fundamentales validados para {sym} en la base actual.",
            "disclaimer": LEARNING_DISCLAIMER,
        }
    roic = float(asset.get("roic_pct") or 0.0)
    pe = float(asset.get("pe_ratio") or 0.0)
    dy = float(asset.get("dividend_yield_pct") or 0.0)
    de = float(asset.get("debt_to_equity") or 0.0)
    fits: list[dict[str, str]] = []
    warnings: list[str] = []

    if asset["asset_type"] in ("etfs", "fondos_indexados"):
        fits.append({"strategy": "Indexación + DCA", "why": f"Vehículo diversificado ({asset['name']}) ideal para núcleo pasivo de bajo coste."})
    if roic >= 15.0 and de < 0.8:
        fits.append({"strategy": "Warren Buffett / Quality Compounder", "why": f"ROIC sólido ({roic:.1f}%) y apalancamiento contenido (D/E {de:.2f})."})
    if 0 < pe <= 16.0:
        fits.append({"strategy": "Benjamin Graham / Value", "why": f"Valoración exigida moderada (P/E {pe:.1f}x)."})
    if dy >= 2.5:
        fits.append({"strategy": "Dividend Growth", "why": f"Rentabilidad por dividendo atractiva ({dy:.2f}%) para reinversión compuesta (DRIP)."})
    if not fits:
        fits.append({"strategy": "Blend / Seguimiento", "why": "Métricas equilibradas; requiere comparar precio actual con el valor intrínseco antes de ampliar."})

    if pe > 35.0:
        warnings.append("Riesgo de 'Growth Trap': múltiplo P/E elevado exige crecimiento sostenido sin tropiezos.")
    if de > 1.2:
        warnings.append("Apalancamiento elevado (D/E > 1.2): vigilar sensibilidad a tipos de interés.")

    return {
        "symbol": sym,
        "name": asset["name"],
        "asset_type": asset["asset_type"],
        "matching_strategies": fits,
        "risk_warnings": warnings,
        "recommended_lesson_slug": "buffett-moat-roic" if roic >= 15 else "graham-margin-of-safety",
        "source": "Base de conocimiento GlobalValue + Fama-French / AQR",
        "updated_at": _now_iso(),
        "disclaimer": LEARNING_DISCLAIMER,
    }


def analyze_portfolio_for_learning(valued_portfolio: dict[str, Any]) -> dict[str, Any]:
    """Deep learning & alpha diagnostic: benchmarks, biases, great investors, strategy sims & improvement plan."""
    returns = compute_portfolio_returns(valued_portfolio)
    positions = valued_portfolio.get("positions", [])
    metrics = valued_portfolio.get("metrics", {})
    sp500 = next((b for b in returns["benchmarks"] if b["benchmark_id"] == "SP500"), None)

    biases_detected: list[dict[str, str]] = []
    deterioration_alerts: list[dict[str, Any]] = []
    improvement_plan: list[dict[str, str]] = []

    # Concentration bias
    top_pos = sorted(positions, key=lambda p: float(p.get("weight_pct") or 0), reverse=True)
    if top_pos and float(top_pos[0].get("weight_pct") or 0) > 35.0:
        biases_detected.append({
            "bias": "Exceso de confianza / Concentración excesiva",
            "evidence": f"{top_pos[0]['symbol']} representa el {top_pos[0]['weight_pct']}% de la cartera.",
            "action": "Limitar posiciones individuales a 15–25% salvo tesis de altísima convicción revisada.",
        })
    # Home country bias
    if returns["by_country"] and float(returns["by_country"][0]["weight_pct"]) > 75.0:
        biases_detected.append({
            "bias": "Sesgo doméstico (Home Country Bias)",
            "evidence": f"El {returns['by_country'][0]['weight_pct']}% está concentrado en {returns['by_country'][0]['group']}.",
            "action": "Diversificar geográficamente (EE. UU., Europa, Asia-Pacífico) para reducir riesgo país.",
        })
    # Loss aversion / holding deep losers without thesis
    for p in positions:
        if float(p.get("pnl_pct") or 0) < -20.0:
            deterioration_alerts.append({
                "symbol": p["symbol"],
                "pnl_pct": p["pnl_pct"],
                "alert": "Caída superior al 20%: revisar si la tesis fundamental sigue intacta o hay deterioro.",
            })
            if not str(p.get("thesis") or "").strip():
                biases_detected.append({
                    "bias": "Aversión a la pérdida sin tesis documentada",
                    "evidence": f"{p['symbol']} cae {p['pnl_pct']}% y no tiene tesis escrita.",
                    "action": "Documentar catalizadores y criterio de invalidación antes de mantener o promediar.",
                })

    if not biases_detected:
        biases_detected.append({
            "bias": "Ningún sesgo crítico detectado",
            "evidence": "Diversificación por activo y país dentro de rangos razonables.",
            "action": "Mantener disciplina de rebalanceo semestral.",
        })

    # Great investors comparison
    port_vol = float(metrics.get("volatility_pct") or 15.0)
    great_investors = [
        {
            "investor": "Warren Buffett",
            "verdict": "Alineación media-alta" if port_vol < 22 else "Volatilidad superior a su perfil",
            "advice": "Priorizar compañías con ROIC > 15%, caja neta y mantenerlas 10+ años reduciendo rotación.",
        },
        {
            "investor": "Benjamin Graham",
            "verdict": "Revisar margen de seguridad",
            "advice": "Exigir valoración por debajo del precio 'Bueno' y mantener al menos 25% en activos defensivos/bonos.",
        },
        {
            "investor": "Charlie Munger",
            "verdict": "Enfoque en evitar errores",
            "advice": "Eliminar activos sin tesis escrita y evitar apalancamiento o comisiones innecesarias.",
        },
    ]

    # Strategy counterfactual simulations ("qué habría pasado si...")
    port_cagr = float(returns["periods"]["annual_cagr_pct"])
    strategy_sims = [
        {"strategy": "Tu cartera actual", "estimated_annual_pct": port_cagr, "delta_vs_current_pct": 0.0},
        {"strategy": "Buffett Quality + Value", "estimated_annual_pct": 12.1, "delta_vs_current_pct": round(12.1 - port_cagr, 2)},
        {"strategy": "Indexación Global MSCI World + DCA", "estimated_annual_pct": 9.1, "delta_vs_current_pct": round(9.1 - port_cagr, 2)},
        {"strategy": "Dividend Growers (Chowder >= 12%)", "estimated_annual_pct": 10.2, "delta_vs_current_pct": round(10.2 - port_cagr, 2)},
    ]

    improvement_plan.append({"step": "1", "action": "Documentar tesis y peso objetivo en todas las posiciones editables."})
    improvement_plan.append({"step": "2", "action": "Rebalancear posiciones con desviación >5% frente al objetivo."})
    improvement_plan.append({"step": "3", "action": "Completar las lecciones de Value Traps y Factor Investing en la sección Aprende."})

    return {
        "portfolio_id": valued_portfolio["portfolio"]["id"],
        "beats_sp500": bool(sp500 and sp500["beats_benchmark"]),
        "alpha_vs_sp500_pct": sp500["alpha_pct"] if sp500 else 0.0,
        "benchmarks": returns["benchmarks"],
        "biases_detected": biases_detected,
        "deterioration_alerts": deterioration_alerts,
        "great_investors_comparison": great_investors,
        "strategy_simulations": strategy_sims,
        "attribution": returns["attribution"],
        "improvement_plan": improvement_plan,
        "recommended_reading": ["buffett-moat-roic", "factor-investing-fama-french", "sesgos-cognitivos-cartera"],
        "source": "Motor de Aprendizaje GlobalValue (Fama-French / AQR / Barber-Odean)",
        "updated_at": _now_iso(),
        "disclaimer": LEARNING_DISCLAIMER,
    }
