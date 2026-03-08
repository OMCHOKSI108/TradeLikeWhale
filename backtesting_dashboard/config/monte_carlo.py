import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
from scipy import stats

from backtester.metrics import compute_cagr, compute_max_drawdown, compute_sharpe


# --------------------------------------------------------------------------------------
# Trade-level Monte Carlo resampling
# --------------------------------------------------------------------------------------
def monte_carlo_trade_resampling(
    trades: pd.DataFrame,
    n_sim: int = 1000,
    replace: bool = True,
    seed: int = None,
) -> List[Dict[str, Any]]:
    """
    Resample trades with replacement to generate distribution of performance.
    Returns list of dicts with metrics per simulation.
    """
    if trades.empty:
        return []
    rng = np.random.default_rng(seed)
    pnl_series = trades["pnl"].values
    results = []
    for i in range(n_sim):
        # Resample trades
        sampled_pnl = rng.choice(pnl_series, size=len(pnl_series), replace=replace)
        cum_pnl = np.cumsum(sampled_pnl)
        equity = 100 + cum_pnl  # assume starting equity 100
        equity_series = pd.Series(equity)
        returns = equity_series.pct_change().dropna()
        # Metrics
        cagr = compute_cagr(equity_series)
        max_dd = compute_max_drawdown(equity_series)
        sharpe = compute_sharpe(returns)
        results.append({
            "sim": i,
            "cagr": cagr,
            "max_drawdown": max_dd,
            "sharpe": sharpe,
            "final_equity": equity_series.iloc[-1],
        })
    return results


# --------------------------------------------------------------------------------------
# Confidence intervals
# --------------------------------------------------------------------------------------
def compute_confidence_intervals(
    mc_results: List[Dict[str, Any]],
    metrics: List[str] = None,
    confidence: float = 0.95,
) -> Dict[str, Tuple[float, float]]:
    """
    Compute confidence intervals for specified metrics.
    Returns dict: metric -> (lower, upper).
    """
    if metrics is None:
        metrics = ["cagr", "max_drawdown", "sharpe", "final_equity"]
    ci = {}
    alpha = 1 - confidence
    for m in metrics:
        values = [r[m] for r in mc_results if m in r]
        if values:
            lower = np.percentile(values, 100 * alpha / 2)
            upper = np.percentile(values, 100 * (1 - alpha / 2))
            ci[m] = (lower, upper)
    return ci


# --------------------------------------------------------------------------------------
# Worst-case drawdown simulation
# --------------------------------------------------------------------------------------
def worst_drawdown_simulation(
    trades: pd.DataFrame,
    n_sim: int = 1000,
    seed: int = None,
) -> Dict[str, Any]:
    """
    Simulate worst-case drawdown via trade resampling.
    Returns dict with worst drawdown and percentile.
    """
    mc = monte_carlo_trade_resampling(trades, n_sim=n_sim, seed=seed)
    if not mc:
        return {"worst_drawdown": 0.0, "percentile_95": 0.0}
    dds = [r["max_drawdown"] for r in mc]
    return {
        "worst_drawdown": max(dds),
        "percentile_95": np.percentile(dds, 95),
        "mean_drawdown": np.mean(dds),
    }


# --------------------------------------------------------------------------------------
# Stability probability
# --------------------------------------------------------------------------------------
def stability_probability(
    mc_results: List[Dict[str, Any]],
    metric: str = "cagr",
    threshold: float = 0.0,
) -> float:
    """
    Fraction of simulations where metric >= threshold.
    """
    if not mc_results:
        return 0.0
    values = [r[metric] for r in mc_results if metric in r]
    if not values:
        return 0.0
    return np.mean(np.array(values) >= threshold)


# --------------------------------------------------------------------------------------
# Monte Carlo confidence score (0–1)
# --------------------------------------------------------------------------------------
def monte_carlo_confidence_score(
    trades: pd.DataFrame,
    n_sim: int = 1000,
    seed: int = None,
) -> float:
    """
    Aggregate confidence score based on:
    - Fraction of simulations with positive CAGR
    - Fraction with max drawdown < 30%
    - Fraction with Sharpe > 0.5
    Returns 0–1.
    """
    mc = monte_carlo_trade_resampling(trades, n_sim=n_sim, seed=seed)
    if not mc:
        return 0.0
    pos_cagr = np.mean([r["cagr"] > 0 for r in mc])
    dd_ok = np.mean([r["max_drawdown"] < 0.3 for r in mc])
    sharpe_ok = np.mean([r["sharpe"] > 0.5 for r in mc])
    return (pos_cagr + dd_ok + sharpe_ok) / 3.0


# --------------------------------------------------------------------------------------
# Bootstrap trade distribution
# --------------------------------------------------------------------------------------
def bootstrap_trade_distribution(
    trades: pd.DataFrame,
    n_sim: int = 1000,
    seed: int = None,
) -> Dict[str, Any]:
    """
    Bootstrap trade PnL distribution to estimate uncertainty.
    Returns mean, std, and confidence intervals of mean PnL.
    """
    if trades.empty:
        return {"mean_pnl": 0.0, "std_pnl": 0.0, "ci_mean": (0.0, 0.0)}
    rng = np.random.default_rng(seed)
    pnl = trades["pnl"].values
    boot_means = []
    for _ in range(n_sim):
        sample = rng.choice(pnl, size=len(pnl), replace=True)
        boot_means.append(sample.mean())
    ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])
    return {
        "mean_pnl": pnl.mean(),
        "std_pnl": pnl.std(),
        "ci_mean": (ci_low, ci_high),
        "bootstrap_mean": np.mean(boot_means),
        "bootstrap_std": np.std(boot_means),
    }


# --------------------------------------------------------------------------------------
# Full Monte Carlo analysis
# --------------------------------------------------------------------------------------
def monte_carlo_analysis(
    trades: pd.DataFrame,
    n_sim: int = 1000,
    seed: int = None,
) -> Dict[str, Any]:
    """
    Run full Monte Carlo analysis: resampling, confidence intervals, worst drawdown, stability.
    """
    mc = monte_carlo_trade_resampling(trades, n_sim=n_sim, seed=seed)
    ci = compute_confidence_intervals(mc)
    worst_dd = worst_drawdown_simulation(trades, n_sim=n_sim, seed=seed)
    stability_prob = stability_probability(mc, metric="cagr", threshold=0.0)
    confidence_score = monte_carlo_confidence_score(trades, n_sim=n_sim, seed=seed)
    boot_dist = bootstrap_trade_distribution(trades, n_sim=n_sim, seed=seed)
    return {
        "simulations": mc,
        "confidence_intervals": ci,
        "worst_drawdown": worst_dd,
        "stability_probability": stability_prob,
        "confidence_score": confidence_score,
        "bootstrap_distribution": boot_dist,
    }
