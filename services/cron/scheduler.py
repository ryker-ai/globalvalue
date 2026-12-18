"""Module H: Scheduled cron jobs & reactive event triggers for GlobalValue."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


CRON_SCHEDULE: list[dict[str, str]] = [
    {"job": "daily_sync", "cron": "0 2 * * *", "description": "02:00 UTC: Sync universo, fundamentales y precios (Eulerpool primary)"},
    {"job": "recalculate_buffett_scores", "cron": "0 3 * * *", "description": "03:00 UTC: Recalcular buffett_scores y sostenibilidad de dividendos"},
    {"job": "regenerate_predictions", "cron": "0 4 * * *", "description": "04:00 UTC: Regenerar predicciones probabilísticas con Chronos-3"},
    {"job": "poll_news_and_horizon", "cron": "*/15 * * * *", "description": "Cada 15 min: GDELT + Alpha Vantage News + Horizon Risk Index"},
    {"job": "sync_economic_calendar", "cron": "0 */6 * * *", "description": "Cada 6h: Calendario económico (biquote) → alimenta contexto Chronos-3"},
    {"job": "weekly_backtest_calibration", "cron": "0 5 * * 0", "description": "Domingo 05:00 UTC: Backtesting 24m + calibración conformal P10–P90"},
]


@dataclass
class ReactiveTriggerEngine:
    """Evaluates reactive triggers with per-ticker daily cooldown (max 3/day/ticker)."""

    max_alerts_per_day_per_ticker: int = 3
    _daily_counts: dict[tuple[str, str], int] = field(default_factory=dict)

    def _can_emit(self, ticker: str, day_key: str) -> bool:
        key = (ticker.upper(), day_key)
        count = self._daily_counts.get(key, 0)
        if count >= self.max_alerts_per_day_per_ticker:
            return False
        self._daily_counts[key] = count + 1
        return True

    def evaluate_events(
        self,
        *,
        ticker: str,
        current_price: float,
        p10: float,
        p90: float,
        buffett_score_delta: float,
        news_impact_score: float,
        hours_to_high_impact_event: float | None = None,
    ) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        day_key = now.strftime("%Y-%m-%d")
        actions: list[dict[str, Any]] = []

        if news_impact_score < -0.7 and self._can_emit(ticker, day_key):
            actions.append(
                {
                    "type": "PUSH_IMMEDIATE",
                    "ticker": ticker.upper(),
                    "reason": f"Noticia de alto impacto negativo (impact_score={news_impact_score:.2f} < -0.7).",
                    "timestamp": now.isoformat(),
                }
            )

        if buffett_score_delta <= -10.0 and self._can_emit(ticker, day_key):
            actions.append(
                {
                    "type": "SIGNAL_REVIEW",
                    "ticker": ticker.upper(),
                    "reason": f"Caída del Buffett Score de {buffett_score_delta:.1f} puntos (≥10 pts).",
                    "timestamp": now.isoformat(),
                }
            )

        if (current_price <= p10 or current_price >= p90) and self._can_emit(ticker, day_key):
            band_side = "P10 (banda inferior)" if current_price <= p10 else "P90 (banda superior)"
            actions.append(
                {
                    "type": "WINDOW_NOTIFICATION",
                    "ticker": ticker.upper(),
                    "reason": f"El precio ({current_price:.2f}) cruzó {band_side} del escenario probabilístico.",
                    "timestamp": now.isoformat(),
                }
            )

        if hours_to_high_impact_event is not None and hours_to_high_impact_event < 24.0:
            actions.append(
                {
                    "type": "RERUN_CHRONOS3_WITH_CONTEXT",
                    "ticker": ticker.upper(),
                    "reason": f"Evento económico de alto impacto en {hours_to_high_impact_event:.1f}h (<24h).",
                    "timestamp": now.isoformat(),
                }
            )

        return actions
