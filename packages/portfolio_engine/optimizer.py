"""Portfolio optimization wrapper for skfolio (Module F).

Technical notes from Section 2.5:
- skfolio `fit(X)` expects RETURNS, never raw prices.
- `CombinatorialPurgedCV.split()` yields `(train_indices, test_folds)` where
  `test_folds` is a list of fold arrays — unpacked explicitly below.
- Rebalance suggestions are strictly advisory (`advisory_only=True`).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Literal, Optional, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import minimize

StrategyName = Literal[
    "mean_risk",
    "min_cvar",
    "risk_parity",
    "max_diversification",
    "hrp",
    "herc",
    "nco",
]

try:
    from skfolio import RiskMeasure
    from skfolio.model_selection import CombinatorialPurgedCV
    from skfolio.optimization import (
        HierarchicalEqualRiskContribution,
        HierarchicalRiskParity,
        MaximumDiversification,
        MeanRisk,
        NestedClustersOptimization,
        ObjectiveFunction,
        RiskBudgeting,
    )

    HAS_SKFOLIO = True
except Exception:
    HAS_SKFOLIO = False


@dataclass(frozen=True)
class OptimizationResult:
    strategy: str
    engine: str
    weights: dict[str, float]
    metrics: dict[str, float]
    efficient_frontier: list[dict[str, float]]
    advisory_only: bool = True
    disclaimer: str = "Sugerencia informativa de optimización estadística, no una orden ni asesoramiento financiero."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RebalanceSuggestion:
    orders: list[dict[str, Any]]
    total_turnover: float
    estimated_cost_usd: float
    advisory_only: bool = True
    disclaimer: str = "Sugerencia informativa de rebalanceo, no una orden ejecutable automática."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WalkForwardResult:
    strategy: str
    folds_evaluated: int
    annualized_return: float
    annualized_volatility: float
    sharpe_ratio: float
    max_drawdown: float
    avg_turnover: float
    total_transaction_cost_pct: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def prices_to_returns(price_frame: pd.DataFrame) -> pd.DataFrame:
    """Convert raw price DataFrame to simple daily returns (required by skfolio fit(X))."""
    returns = price_frame.pct_change().dropna(how="any")
    if returns.empty:
        raise ValueError("Insufficient price history to compute returns.")
    return returns


def unpack_cpcv_splits(cpcv_splits: Any) -> list[tuple[np.ndarray, np.ndarray]]:
    """Safely unpack CombinatorialPurgedCV.split() where test_folds is a list of arrays."""
    unpacked: list[tuple[np.ndarray, np.ndarray]] = []
    for train_idx, test_folds in cpcv_splits:
        if isinstance(test_folds, (list, tuple)):
            test_idx = np.concatenate([np.asarray(fold, dtype=int) for fold in test_folds])
        else:
            test_idx = np.asarray(test_folds, dtype=int)
        unpacked.append((np.asarray(train_idx, dtype=int), test_idx))
    return unpacked


class PortfolioOptimizer:
    """Convex & hierarchical portfolio optimizer with skfolio + scipy fallback."""

    @staticmethod
    def _portfolio_metrics(returns: pd.DataFrame, weights: np.ndarray, risk_free_rate: float = 0.03) -> dict[str, float]:
        port_rets = returns.to_numpy() @ weights
        ann_ret = float(np.mean(port_rets) * 252.0)
        ann_vol = float(np.std(port_rets, ddof=1) * math.sqrt(252.0))
        sharpe = (ann_ret - risk_free_rate) / max(ann_vol, 1e-9)

        downside = port_rets[port_rets < 0]
        downside_vol = float(np.std(downside, ddof=1) * math.sqrt(252.0)) if len(downside) > 1 else ann_vol
        sortino = (ann_ret - risk_free_rate) / max(downside_vol, 1e-9)

        cum = np.cumprod(1.0 + port_rets)
        peak = np.maximum.accumulate(cum)
        dd = (cum - peak) / np.maximum(peak, 1e-9)
        max_dd = float(np.min(dd))

        var_95 = float(np.percentile(port_rets, 5))
        tail = port_rets[port_rets <= var_95]
        cvar_95 = float(np.mean(tail)) if len(tail) > 0 else var_95

        return {
            "annualized_return": round(ann_ret, 4),
            "annualized_volatility": round(ann_vol, 4),
            "sharpe_ratio": round(sharpe, 4),
            "sortino_ratio": round(sortino, 4),
            "max_drawdown": round(max_dd, 4),
            "var_95_daily": round(var_95, 4),
            "cvar_95_daily": round(cvar_95, 4),
        }

    def _fit_skfolio(
        self,
        returns: pd.DataFrame,
        strategy: StrategyName,
        max_weight: float,
    ) -> np.ndarray:
        if strategy == "mean_risk":
            model = MeanRisk(
                objective_function=ObjectiveFunction.MAXIMIZE_RATIO,
                risk_measure=RiskMeasure.VARIANCE,
                max_weights=max_weight,
            )
        elif strategy == "min_cvar":
            model = MeanRisk(
                objective_function=ObjectiveFunction.MINIMIZE_RISK,
                risk_measure=RiskMeasure.CVAR,
                max_weights=max_weight,
            )
        elif strategy == "risk_parity":
            model = RiskBudgeting(risk_measure=RiskMeasure.VARIANCE, max_weights=max_weight)
        elif strategy == "max_diversification":
            model = MaximumDiversification(max_weights=max_weight)
        elif strategy == "hrp":
            model = HierarchicalRiskParity(risk_measure=RiskMeasure.VARIANCE, max_weights=max_weight)
        elif strategy == "herc":
            model = HierarchicalEqualRiskContribution(risk_measure=RiskMeasure.CVAR, max_weights=max_weight)
        elif strategy == "nco":
            model = NestedClustersOptimization(
                inner_estimator=MeanRisk(objective_function=ObjectiveFunction.MINIMIZE_RISK),
                outer_estimator=RiskBudgeting(),
            )
        else:
            raise ValueError(f"Unsupported strategy: {strategy}")

        model.fit(returns)
        return np.asarray(model.weights_, dtype=float)

    def _fit_scipy_fallback(
        self,
        returns: pd.DataFrame,
        strategy: StrategyName,
        max_weight: float,
    ) -> np.ndarray:
        n = returns.shape[1]
        mu = returns.mean().to_numpy() * 252.0
        cov = returns.cov().to_numpy() * 252.0 + np.eye(n) * 1e-6
        vols = np.sqrt(np.diag(cov))
        x0 = np.full(n, 1.0 / n)
        bounds = [(0.0, max_weight) for _ in range(n)]
        constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

        if strategy == "mean_risk":
            obj = lambda w: -(float(w @ mu) - 0.03) / math.sqrt(max(float(w @ cov @ w), 1e-9))
        elif strategy == "min_cvar":
            mat = returns.to_numpy()
            def obj(w: np.ndarray) -> float:
                pr = mat @ w
                q = np.percentile(pr, 5)
                tail = pr[pr <= q]
                return -float(np.mean(tail)) if len(tail) else -float(q)
        elif strategy in ("risk_parity", "hrp", "herc", "nco"):
            def obj(w: np.ndarray) -> float:
                port_var = max(float(w @ cov @ w), 1e-9)
                rc = w * (cov @ w) / port_var
                target = 1.0 / n
                return float(np.sum((rc - target) ** 2))
        elif strategy == "max_diversification":
            obj = lambda w: -float(w @ vols) / math.sqrt(max(float(w @ cov @ w), 1e-9))
        else:
            raise ValueError(f"Unsupported strategy: {strategy}")

        res = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=constraints)
        w = res.x if res.success else x0
        w = np.clip(w, 0.0, max_weight)
        return w / np.sum(w)

    def _efficient_frontier(self, returns: pd.DataFrame, max_weight: float, points: int = 8) -> list[dict[str, float]]:
        n = returns.shape[1]
        mu = returns.mean().to_numpy() * 252.0
        cov = returns.cov().to_numpy() * 252.0 + np.eye(n) * 1e-6
        bounds = [(0.0, max_weight) for _ in range(n)]
        x0 = np.full(n, 1.0 / n)

        min_r, max_r = float(np.min(mu)), float(np.max(mu))
        targets = np.linspace(min_r, max_r, points)
        frontier: list[dict[str, float]] = []
        for target_r in targets:
            constraints = [
                {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
                {"type": "ineq", "fun": lambda w, tr=target_r: float(w @ mu) - tr},
            ]
            res = minimize(lambda w: float(w @ cov @ w), x0, method="SLSQP", bounds=bounds, constraints=constraints)
            w = res.x if res.success else x0
            vol = math.sqrt(max(float(w @ cov @ w), 1e-9))
            ret = float(w @ mu)
            frontier.append({"volatility": round(vol, 4), "expected_return": round(ret, 4)})
        return frontier

    def optimize(
        self,
        price_history: dict[str, Sequence[float]],
        strategy: StrategyName = "mean_risk",
        max_weight: float = 0.40,
    ) -> OptimizationResult:
        """Optimize portfolio weights from asset price histories (converts to returns)."""
        df_prices = pd.DataFrame(price_history).dropna()
        if df_prices.shape[1] < 2 or len(df_prices) < 30:
            raise ValueError("Se requieren al menos 2 activos y 30 observaciones para optimizar.")

        returns = prices_to_returns(df_prices)
        effective_max = max(max_weight, 1.0 / df_prices.shape[1] + 1e-4)

        engine_used = "skfolio"
        if HAS_SKFOLIO:
            try:
                weights_arr = self._fit_skfolio(returns, strategy=strategy, max_weight=effective_max)
            except Exception:
                engine_used = "scipy_convex_fallback"
                weights_arr = self._fit_scipy_fallback(returns, strategy=strategy, max_weight=effective_max)
        else:
            engine_used = "scipy_convex_fallback"
            weights_arr = self._fit_scipy_fallback(returns, strategy=strategy, max_weight=effective_max)

        weights_arr = np.clip(weights_arr, 0.0, 1.0)
        weights_arr = weights_arr / np.sum(weights_arr)
        weights_map = {col: round(float(w), 4) for col, w in zip(returns.columns, weights_arr)}
        metrics = self._portfolio_metrics(returns, weights_arr)
        frontier = self._efficient_frontier(returns, max_weight=effective_max)

        return OptimizationResult(
            strategy=strategy,
            engine=engine_used,
            weights=weights_map,
            metrics=metrics,
            efficient_frontier=frontier,
        )

    @staticmethod
    def suggest_rebalance(
        current_weights: dict[str, float],
        target_weights: dict[str, float],
        portfolio_value_usd: float,
        fee_bps: float = 10.0,
    ) -> RebalanceSuggestion:
        """Compute advisory rebalance delta and estimated transaction costs."""
        all_tickers = sorted(set(current_weights) | set(target_weights))
        orders: list[dict[str, Any]] = []
        turnover_sum = 0.0

        for ticker in all_tickers:
            curr = float(current_weights.get(ticker, 0.0))
            targ = float(target_weights.get(ticker, 0.0))
            delta = targ - curr
            turnover_sum += abs(delta)
            if abs(delta) < 0.005:
                continue
            amount = abs(delta) * portfolio_value_usd
            orders.append(
                {
                    "ticker": ticker,
                    "action": "AUMENTAR_PESO" if delta > 0 else "REDUCIR_PESO",
                    "current_weight": round(curr, 4),
                    "target_weight": round(targ, 4),
                    "delta_weight": round(delta, 4),
                    "estimated_amount_usd": round(amount, 2),
                }
            )

        total_turnover = turnover_sum / 2.0
        estimated_cost = portfolio_value_usd * turnover_sum * (fee_bps / 10000.0)
        return RebalanceSuggestion(
            orders=orders,
            total_turnover=round(total_turnover, 4),
            estimated_cost_usd=round(estimated_cost, 2),
        )

    def simulate_walk_forward(
        self,
        price_history: dict[str, Sequence[float]],
        strategy: StrategyName = "mean_risk",
        train_window: int = 126,
        test_window: int = 42,
        fee_bps: float = 10.0,
    ) -> WalkForwardResult:
        """Walk-forward backtest accounting for turnover and transaction costs."""
        df_prices = pd.DataFrame(price_history).dropna()
        returns = prices_to_returns(df_prices)
        n = len(returns)
        if n < train_window + test_window:
            raise ValueError("Histórico insuficiente para simulación walk-forward.")

        oos_rets: list[float] = []
        turnovers: list[float] = []
        prev_w: Optional[np.ndarray] = None
        folds = 0
        total_cost = 0.0

        for start in range(0, n - train_window - test_window + 1, test_window):
            train_df = returns.iloc[start : start + train_window]
            test_df = returns.iloc[start + train_window : start + train_window + test_window]
            w = self._fit_scipy_fallback(train_df, strategy=strategy, max_weight=0.45)
            turnover = float(np.sum(np.abs(w - prev_w)) / 2.0) if prev_w is not None else 0.0
            cost = turnover * (fee_bps / 10000.0)
            total_cost += cost
            turnovers.append(turnover)
            fold_rets = (test_df.to_numpy() @ w).tolist()
            if fold_rets:
                fold_rets[0] -= cost
            oos_rets.extend(fold_rets)
            prev_w = w
            folds += 1

        arr = np.asarray(oos_rets, dtype=float)
        ann_ret = float(np.mean(arr) * 252.0)
        ann_vol = float(np.std(arr, ddof=1) * math.sqrt(252.0))
        sharpe = (ann_ret - 0.03) / max(ann_vol, 1e-9)
        cum = np.cumprod(1.0 + arr)
        peak = np.maximum.accumulate(cum)
        max_dd = float(np.min((cum - peak) / np.maximum(peak, 1e-9)))

        return WalkForwardResult(
            strategy=strategy,
            folds_evaluated=folds,
            annualized_return=round(ann_ret, 4),
            annualized_volatility=round(ann_vol, 4),
            sharpe_ratio=round(sharpe, 4),
            max_drawdown=round(max_dd, 4),
            avg_turnover=round(float(np.mean(turnovers)) if turnovers else 0.0, 4),
            total_transaction_cost_pct=round(total_cost * 100.0, 4),
        )
