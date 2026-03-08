import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, List
from scipy import stats


# --------------------------------------------------------------------------------------
# Core performance metrics
# --------------------------------------------------------------------------------------
def compute_cagr(equity: pd.Series) -> float:
    """Compound Annual Growth Rate."""
    if equity.empty or equity.iloc[0] == 0:
        return 0.0
    total_return = equity.iloc[-1] / equity.iloc[0] - 1
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    return (total_return + 1) ** (1 / years) - 1 if years > 0 else 0.0


def compute_annual_volatility(returns: pd.Series) -> float:
    """Annualized volatility of returns."""
    if returns.empty:
        return 0.0
    # Approximate trading periods per year for 1min data
    periods_per_year = 252 * 24 * 60
    return returns.std() * np.sqrt(periods_per_year)


def compute_sharpe(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Sharpe ratio (annualized)."""
    if returns.empty or returns.std() == 0:
        return 0.0
    excess = returns - risk_free_rate / (252 * 24 * 60)
    periods_per_year = 252 * 24 * 60
    return excess.mean() / excess.std() * np.sqrt(periods_per_year)


def compute_sortino(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Sortino ratio (downside deviation)."""
    if returns.empty:
        return 0.0
    excess = returns - risk_free_rate / (252 * 24 * 60)
    downside = excess[excess < 0]
    if downside.empty or downside.std() == 0:
        return 0.0
    periods_per_year = 252 * 24 * 60
    return excess.mean() / downside.std() * np.sqrt(periods_per_year)


def compute_calmar(equity: pd.Series) -> float:
    """Calmar ratio = CAGR / Max Drawdown."""
    cagr = compute_cagr(equity)
    max_dd = compute_max_drawdown(equity)
    return cagr / max_dd if max_dd != 0 else 0.0


def compute_max_drawdown(equity: pd.Series) -> float:
    """Maximum drawdown (fraction)."""
    if equity.empty:
        return 0.0
    cummax = equity.expanding().max()
    drawdown = (equity - cummax) / cummax
    return -drawdown.min()


def compute_profit_factor(trades: pd.DataFrame) -> float:
    """Gross profit / gross loss."""
    if trades.empty:
        return 0.0
    wins = trades[trades["pnl"] > 0]["pnl"].sum()
    losses = abs(trades[trades["pnl"] < 0]["pnl"].sum())
    return wins / losses if losses != 0 else np.inf


def compute_expectancy(trades: pd.DataFrame) -> float:
    """Average trade PnL."""
    if trades.empty:
        return 0.0
    return trades["pnl"].mean()


def compute_win_rate(trades: pd.DataFrame) -> float:
    """Win rate as fraction."""
    if trades.empty:
        return 0.0
    wins = (trades["pnl"] > 0).sum()
    return wins / len(trades)


# --------------------------------------------------------------------------------------
# Risk metrics
# --------------------------------------------------------------------------------------
def compute_ulcer_index(equity: pd.Series) -> float:
    """Ulcer Index (downside risk)."""
    if equity.empty:
        return 0.0
    cummax = equity.expanding().max()
    drawdown = (equity - cummax) / cummax
    return np.sqrt((drawdown ** 2).mean())


def compute_recovery_factor(equity: pd.Series) -> float:
    """Total return / max drawdown."""
    if equity.empty:
        return 0.0
    total_return = equity.iloc[-1] / equity.iloc[0] - 1
    max_dd = compute_max_drawdown(equity)
    return total_return / max_dd if max_dd != 0 else 0.0


def compute_max_consecutive_losses(trades: pd.DataFrame) -> int:
    """Maximum consecutive losing trades."""
    if trades.empty:
        return 0
    losses = trades["pnl"] < 0
    consec = losses.astype(int).groupby((losses != losses.shift()).cumsum()).sum()
    return consec.max() if not consec.empty else 0


def compute_skewness(returns: pd.Series) -> float:
    """Skewness of returns."""
    if returns.empty or len(returns) < 3:
        return 0.0
    return stats.skew(returns, bias=False)


def compute_kurtosis(returns: pd.Series) -> float:
    """Excess kurtosis of returns."""
    if returns.empty or len(returns) < 4:
        return 0.0
    return stats.kurtosis(returns, bias=False)


def compute_downside_deviation(returns: pd.Series, target: float = 0.0) -> float:
    """Downside deviation below target."""
    if returns.empty:
        return 0.0
    downside = np.minimum(returns - target, 0)
    periods_per_year = 252 * 24 * 60
    return np.sqrt((downside ** 2).mean()) * np.sqrt(periods_per_year)


def compute_risk_of_ruin(trades: pd.DataFrame) -> float:
    """Risk of ruin (approximation)."""
    if trades.empty or len(trades) < 30:
        return 0.0
    win_rate = compute_win_rate(trades)
    avg_win = trades[trades["pnl"] > 0]["pnl"].mean() if (trades["pnl"] > 0).any() else 0.0
    avg_loss = abs(trades[trades["pnl"] < 0]["pnl"].mean()) if (trades["pnl"] < 0).any() else 1.0
    if avg_loss == 0:
        return 0.0
    # Simplified risk of ruin formula
    z = (1 - win_rate) / (1 + (win_rate * avg_win / avg_loss) - 1)
    return z if 0 <= z <= 1 else 0.0


# --------------------------------------------------------------------------------------
# Robustness/stability metrics
# --------------------------------------------------------------------------------------
def compute_parameter_stability_score(param_grid_results: List[Dict[str, Any]]) -> float:
    """Stability of performance across parameter neighborhood."""
    if not param_grid_results:
        return 0.0
    scores = [r.get("score", 0.0) for r in param_grid_results]
    if not scores:
        return 0.0
    mean_score = np.mean(scores)
    std_score = np.std(scores)
    # Stability = 1 - coefficient of variation (capped at 0)
    cv = std_score / mean_score if mean_score != 0 else np.inf
    return max(0.0, 1.0 - cv)


def compute_out_of_sample_sharpe(is_returns: pd.Series, oos_returns: pd.Series) -> float:
    """Sharpe ratio on out-of-sample data."""
    return compute_sharpe(oos_returns)


def compute_out_of_sample_cagr(is_equity: pd.Series, oos_equity: pd.Series) -> float:
    """CAGR on out-of-sample data."""
    return compute_cagr(oos_equity)


def compute_monte_carlo_worst_drawdown(equity: pd.Series, n_sim: int = 1000) -> float:
    """Worst drawdown from Monte Carlo resampling of trades."""
    # Placeholder: requires trade-level resampling; implement in monte_carlo module
    return compute_max_drawdown(equity)


def compute_monte_carlo_confidence_score(equity: pd.Series, n_sim: int = 1000) -> float:
    """Confidence score based on Monte Carlo distribution."""
    # Placeholder: implement in monte_carlo module
    return 0.8


# --------------------------------------------------------------------------------------
# Full performance report
# --------------------------------------------------------------------------------------
def compute_performance_metrics(
    equity: pd.Series,
    trades: pd.DataFrame,
    returns: pd.Series,
    is_equity: pd.Series = None,
    oos_equity: pd.Series = None,
    is_returns: pd.Series = None,
    oos_returns: pd.Series = None,
    param_grid_results: List[Dict] = None,
) -> Dict[str, Any]:
    """Compute institutional-grade metrics."""
    core = {
        "total_trades": len(trades),
        "win_rate": compute_win_rate(trades) * 100,
        "cagr": compute_cagr(equity) * 100,
        "annual_volatility": compute_annual_volatility(returns) * 100,
        "sharpe": compute_sharpe(returns),
        "sortino": compute_sortino(returns),
        "calmar": compute_calmar(equity),
        "profit_factor": compute_profit_factor(trades),
        "expectancy": compute_expectancy(trades),
        "max_drawdown": compute_max_drawdown(equity) * 100,
    }
    risk = {
        "ulcer_index": compute_ulcer_index(equity) * 100,
        "recovery_factor": compute_recovery_factor(equity),
        "max_consecutive_losses": compute_max_consecutive_losses(trades),
        "skewness": compute_skewness(returns),
        "kurtosis": compute_kurtosis(returns),
        "downside_deviation": compute_downside_deviation(returns) * 100,
        "risk_of_ruin": compute_risk_of_ruin(trades),
    }
    robust = {}
    if is_equity is not None and oos_equity is not None:
        robust["out_of_sample_sharpe"] = compute_out_of_sample_sharpe(is_returns, oos_returns)
        robust["out_of_sample_cagr"] = compute_out_of_sample_cagr(is_equity, oos_equity)
    if param_grid_results:
        robust["parameter_stability_score"] = compute_parameter_stability_score(param_grid_results)
    robust["monte_carlo_worst_drawdown"] = compute_monte_carlo_worst_drawdown(equity)
    robust["monte_carlo_confidence_score"] = compute_monte_carlo_confidence_score(equity)
    return {"core": core, "risk": risk, "robustness": robust}
