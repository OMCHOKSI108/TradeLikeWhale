import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any, List, Optional
import warnings

from .metrics import compute_performance_metrics


# --------------------------------------------------------------------------------------
# In-sample / Out-of-sample split
# --------------------------------------------------------------------------------------
def split_is_oos(
    df: pd.DataFrame,
    oos_ratio: float = 0.2,
    anchor_end: Optional[pd.Timestamp] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split data into in-sample (IS) and out-of-sample (OOS).
    If anchor_end is provided, OOS starts after anchor_end.
    Otherwise, split by ratio at the end.
    """
    if anchor_end is not None:
        is_df = df[df["ts"] <= anchor_end]
        oos_df = df[df["ts"] > anchor_end]
    else:
        split_idx = int(len(df) * (1 - oos_ratio))
        is_df = df.iloc[:split_idx]
        oos_df = df.iloc[split_idx:]
    return is_df.reset_index(drop=True), oos_df.reset_index(drop=True)


# --------------------------------------------------------------------------------------
# Overfitting detection
# --------------------------------------------------------------------------------------
def detect_overfitting(is_metrics: Dict[str, Any], oos_metrics: Dict[str, Any], thresholds: Dict[str, float] = None) -> Dict[str, Any]:
    """
    Detect overfitting by comparing IS vs OOS metrics.
    Returns dict of warnings and a boolean flag.
    """
    if thresholds is None:
        thresholds = {
            "sharpe_ratio_drop": 0.5,      # OOS Sharpe less than 50% of IS Sharpe
            "calmar_ratio_drop": 0.6,
            "cagr_drop": 0.4,
            "drawdown_increase": 2.0,      # OOS max drawdown > 2x IS
            "min_oos_trades": 30,
        }
    warnings_list = []
    is_core = is_metrics.get("core", {})
    oos_core = oos_metrics.get("core", {})
    # Sharpe drop
    is_sharpe = is_core.get("sharpe", 0)
    oos_sharpe = oos_core.get("sharpe", 0)
    if is_sharpe > 0.5 and oos_sharpe < is_sharpe * thresholds["sharpe_ratio_drop"]:
        warnings_list.append(f"Sharpe drop: IS {is_sharpe:.2f} -> OOS {oos_sharpe:.2f}")
    # Calmar drop
    is_calmar = is_core.get("calmar", 0)
    oos_calmar = oos_core.get("calmar", 0)
    if is_calmar > 0.2 and oos_calmar < is_calmar * thresholds["calmar_ratio_drop"]:
        warnings_list.append(f"Calmar drop: IS {is_calmar:.2f} -> OOS {oos_calmar:.2f}")
    # CAGR drop
    is_cagr = is_core.get("cagr", 0)
    oos_cagr = oos_core.get("cagr", 0)
    if is_cagr > 5 and oos_cagr < is_cagr * thresholds["cagr_drop"]:
        warnings_list.append(f"CAGR drop: IS {is_cagr:.2f}% -> OOS {oos_cagr:.2f}%")
    # Drawdown increase
    is_dd = is_core.get("max_drawdown", 0)
    oos_dd = oos_core.get("max_drawdown", 0)
    if oos_dd > is_dd * thresholds["drawdown_increase"]:
        warnings_list.append(f"Drawdown increase: IS {is_dd:.2f}% -> OOS {oos_dd:.2f}%")
    # Minimum OOS trades
    oos_trades = oos_core.get("total_trades", 0)
    if oos_trades < thresholds["min_oos_trades"]:
        warnings_list.append(f"Insufficient OOS trades: {oos_trades} < {thresholds['min_oos_trades']}")
    overfit = len(warnings_list) > 0
    return {"overfit": overfit, "warnings": warnings_list}


# --------------------------------------------------------------------------------------
# Safeguards
# --------------------------------------------------------------------------------------
def apply_safeguards(
    equity: pd.Series,
    trades: pd.DataFrame,
    params: Dict[str, Any],
    min_trade_count: int = 50,
    max_drawdown_limit: float = 0.5,
    min_win_rate: float = 0.3,
) -> Dict[str, Any]:
    """
    Apply institutional safeguards.
    Returns dict of passed/failed checks.
    """
    checks = {}
    # Trade count
    checks["trade_count"] = {
        "passed": len(trades) >= min_trade_count,
        "value": len(trades),
        "threshold": min_trade_count,
    }
    # Max drawdown
    max_dd = (equity.expanding().max() - equity) / equity.expanding().max()
    checks["max_drawdown"] = {
        "passed": max_dd.max() <= max_drawdown_limit,
        "value": max_dd.max(),
        "threshold": max_drawdown_limit,
    }
    # Win rate
    if trades.empty:
        win_rate = 0.0
    else:
        win_rate = (trades["pnl"] > 0).mean()
    checks["win_rate"] = {
        "passed": win_rate >= min_win_rate,
        "value": win_rate,
        "threshold": min_win_rate,
    }
    # Parameter realism (example: fast MA < slow MA)
    fast = params.get("fast_ma", 0)
    slow = params.get("slow_ma", 0)
    checks["ma_order"] = {
        "passed": fast < slow,
        "fast": fast,
        "slow": slow,
    }
    # Risk per trade sanity
    risk_per_trade = params.get("risk_per_trade", 0.02)
    checks["risk_per_trade"] = {
        "passed": 0.001 <= risk_per_trade <= 0.1,
        "value": risk_per_trade,
    }
    # Overall pass
    checks["all_passed"] = all(c["passed"] for c in checks.values() if isinstance(c, dict) and "passed" in c)
    return checks


# --------------------------------------------------------------------------------------
# Walk-forward validation (placeholder)
# --------------------------------------------------------------------------------------
def walkforward_validation(
    df: pd.DataFrame,
    strategy_func: callable,
    params: Dict[str, Any],
    windows: int = 5,
    oos_ratio: float = 0.2,
) -> List[Dict[str, Any]]:
    """
    Perform walk-forward validation.
    Returns list of results per window.
    """
    results = []
    n = len(df)
    window_size = n // windows
    for i in range(windows):
        start = i * window_size
        end = (i + 1) * window_size
        window_df = df.iloc[start:end]
        is_df, oos_df = split_is_oos(window_df, oos_ratio=oos_ratio)
        # Run strategy on IS and OOS (placeholder)
        # is_result = strategy_func(is_df, params)
        # oos_result = strategy_func(oos_df, params)
        # results.append({"window": i, "is": is_result, "oos": oos_result})
        # Placeholder
        results.append({"window": i, "is_trades": 0, "oos_trades": 0})
    return results


# --------------------------------------------------------------------------------------
# Stability checks
# --------------------------------------------------------------------------------------
def parameter_stability_check(
    param_grid_results: List[Dict[str, Any]],
    stability_threshold: float = 0.7,
) -> Dict[str, Any]:
    """
    Check performance stability across parameter neighborhood.
    Returns stability score and pass/fail.
    """
    if not param_grid_results:
        return {"stability_score": 0.0, "stable": False}
    scores = [r.get("score", 0.0) for r in param_grid_results]
    if not scores:
        return {"stability_score": 0.0, "stable": False}
    mean_score = np.mean(scores)
    std_score = np.std(scores)
    cv = std_score / mean_score if mean_score != 0 else np.inf
    stability = max(0.0, 1.0 - cv)
    return {
        "stability_score": stability,
        "stable": stability >= stability_threshold,
        "mean_score": mean_score,
        "std_score": std_score,
        "cv": cv,
    }


# --------------------------------------------------------------------------------------
# Full validation report
# --------------------------------------------------------------------------------------
def validate_strategy(
    is_equity: pd.Series,
    oos_equity: pd.Series,
    is_trades: pd.DataFrame,
    oos_trades: pd.DataFrame,
    params: Dict[str, Any],
    param_grid_results: List[Dict] = None,
) -> Dict[str, Any]:
    """
    Run full validation suite: IS/OOS comparison, overfitting detection, safeguards, stability.
    """
    # Compute metrics
    is_returns = is_equity.pct_change().dropna()
    oos_returns = oos_equity.pct_change().dropna()
    is_metrics = compute_performance_metrics(is_equity, is_trades, is_returns)
    oos_metrics = compute_performance_metrics(oos_equity, oos_trades, oos_returns)
    # Overfitting detection
    overfit = detect_overfitting(is_metrics, oos_metrics)
    # Safeguards on OOS
    safeguards = apply_safeguards(oos_equity, oos_trades, params)
    # Stability
    stability = parameter_stability_check(param_grid_results) if param_grid_results else {"stability_score": 0.0, "stable": False}
    # Summary
    passed = not overfit["overfit"] and safeguards["all_passed"] and stability.get("stable", False)
    return {
        "passed": passed,
        "overfitting": overfit,
        "safeguards": safeguards,
        "stability": stability,
        "is_metrics": is_metrics,
        "oos_metrics": oos_metrics,
    }
