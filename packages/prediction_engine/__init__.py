"""GlobalValue probabilistic prediction engine.

Enforces Section 0 (Probability, not certainty):
- Every forecast is a quantile distribution (P10, P50, P90) + direction_prob + volatility + max_drawdown.
- Conformal calibration restores empirical P10-P90 coverage toward 80% when drift > 10pp.
- Rolling 24-month backtesting outputs MAE, MAPE, RMSE, and interval coverage.
- Insufficient history returns status='insufficient_data' and never fabricates numbers.
"""

from .engine import (
    BacktestMetrics,
    ProbabilisticForecast,
    ProbabilisticPredictionEngine,
    RealEstateForecast,
    RealEstatePredictionEngine,
    assert_probabilistic_language,
)

__all__ = [
    "BacktestMetrics",
    "ProbabilisticForecast",
    "ProbabilisticPredictionEngine",
    "RealEstateForecast",
    "RealEstatePredictionEngine",
    "assert_probabilistic_language",
]
