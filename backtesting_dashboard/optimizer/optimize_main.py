from .grid import grid_search
from .random import random_search
from .gradient import gradient_style_search
from ..config.strategy_schema import extract_values, merge_optimized, build_search_space, cartesian_product
from ..config.seed_manager import seed_mgr
import itertools
import json
import random
import time
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple, Callable

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------------------
# Objective function wrapper
# --------------------------------------------------------------------------------------
def objective_factory(
    backtest_func: Callable,
    df_is: pd.DataFrame,
    df_oos: pd.DataFrame,
    metric: str = "calmar",
    minimize: bool = False,
) -> Callable:
    """Return an objective function for optimization."""
    def objective(params: Dict[str, Any]) -> float:
        # Run backtest on IS
        is_result = backtest_func(df_is, params)
        # Validate on OOS
        oos_result = backtest_func(df_oos, params)
        # Extract metric
        if metric in is_result.get("performance", {}).get("core", {}):
            score = is_result["performance"]["core"][metric]
        else:
            score = 0.0
        # Apply penalty for OOS degradation (optional)
        oos_score = oos_result.get("performance", {}).get("core", {}).get(metric, 0.0)
        penalty = max(0, (score - oos_score) * 0.5)  # simple penalty
        final_score = score - penalty
        return -final_score if minimize else final_score
    return objective


# --------------------------------------------------------------------------------------
# Early stopping and convergence
# --------------------------------------------------------------------------------------
def detect_plateau(scores: List[float], window: int = 50, tolerance: float = 1e-4) -> bool:
    """Detect if scores have plateaued over a window."""
    if len(scores) < window:
        return False
    recent = scores[-window:]
    return max(recent) - min(recent) < tolerance


def early_stop_check(
    history: List[Dict],
    patience: int = 100,
    metric: str = "score",
) -> bool:
    """Return True if early stopping criteria met."""
    if len(history) < patience:
        return False
    scores = [h[metric] for h in history[-patience:]]
    return detect_plateau(scores)


# --------------------------------------------------------------------------------------
# Main optimizer
# --------------------------------------------------------------------------------------
def optimize(
    df_is: pd.DataFrame,
    df_oos: pd.DataFrame,
    strategy_params: Dict[str, Dict],
    backtest_func: Callable,
    mode: str = "random",
    n_iter: int = 1000,
    metric: str = "calmar",
    seed: int = None,
    early_stopping: bool = True,
    patience: int = 100,
) -> Dict[str, Any]:
    """
    Run optimization with selected mode.
    Returns dict with best params, history, convergence, and metadata.
    """
    logger.info(f"Starting optimization: mode={mode}, n_iter={n_iter}, metric={metric}")
    
    # Build search space
    search_space = build_search_space(strategy_params)
    search_space_size = np.prod([len(v) for v in search_space.values()])
    logger.info(f"Search space size: {search_space_size}")
    
    # Objective
    objective = objective_factory(backtest_func, df_is, df_oos, metric=metric)
    
    # Run algorithm
    start_time = time.time()
    if mode == "grid":
        logger.info("Running grid search")
        best_params, best_score, history = grid_search(search_space, objective, max_iterations=n_iter)
    elif mode == "gradient":
        logger.info("Running gradient search")
        best_params, best_score, history = gradient_style_search(search_space, objective, n_iter=n_iter, seed=seed)
    else:  # random
        logger.info("Running random search")
        best_params, best_score, history = random_search(search_space, objective, n_iter=n_iter, seed=seed)
    elapsed = time.time() - start_time
    logger.info(f"Optimization completed in {elapsed:.2f}s, best score: {best_score:.4f}")
    
    # Early stopping
    early_stopped = False
    if early_stopping and early_stop_check(history, patience=patience):
        early_stopped = True
        logger.info(f"Early stopping triggered at iteration {len(history)}")
    
    # Convergence score (simple: last score / best score)
    convergence_score = history[-1]["score"] / best_score if best_score != 0 else 0.0
    
    # Merge optimized params into full structure
    final_params = merge_optimized(strategy_params, best_params)
    
    # Export optimization history
    opt_history = [
        {"iteration": h["iteration"], "score": h["score"]} for h in history
    ]
    
    logger.info(f"Final best params: {final_params}")
    
    return {
        "best_params": final_params,
        "best_score": best_score,
        "history": history,
        "optimization_history": opt_history,
        "search_space_size": int(search_space_size),
        "iterations": len(history),
        "elapsed_seconds": elapsed,
        "early_stopped": early_stopped,
        "convergence_score": convergence_score,
        "metric": metric,
    }


# --------------------------------------------------------------------------------------
# Parameter neighborhood stability testing
# --------------------------------------------------------------------------------------
def neighborhood_stability(
    best_params: Dict[str, Any],
    strategy_params: Dict[str, Dict],
    backtest_func: Callable,
    df_is: pd.DataFrame,
    df_oos: pd.DataFrame,
    metric: str = "calmar",
    perturb_pct: float = 0.1,
    n_samples: int = 50,
    seed: int = None,
) -> List[Dict[str, Any]]:
    """Sample parameter neighborhood and evaluate performance."""
    rng = np.random.default_rng(seed)
    results = []
    for _ in range(n_samples):
        perturbed = {}
        for k, v in best_params.items():
            if k in strategy_params and strategy_params[k].get("optimize", False):
                r = strategy_params[k]["range"]
                if isinstance(r[0], (int, float)):
                    step = (r[1] - r[0]) * perturb_pct
                    new_val = v + rng.uniform(-step, step)
                    new_val = np.clip(new_val, r[0], r[1])
                    # Snap to nearest allowed value if discrete
                    if isinstance(r[0], int):
                        new_val = int(round(new_val))
                    perturbed[k] = new_val
                else:
                    perturbed[k] = v
            else:
                perturbed[k] = v
        # Evaluate
        is_result = backtest_func(df_is, perturbed)
        score = is_result.get("performance", {}).get("core", {}).get(metric, 0.0)
        results.append({"params": perturbed, "score": score})
    return results


# --------------------------------------------------------------------------------------
# Export utilities
# --------------------------------------------------------------------------------------
def export_optimization_results(result: Dict[str, Any], path: str) -> None:
    """Export optimization results to JSON."""
    # Remove non-serializable objects (DataFrames, etc.)
    serializable = {
        k: v for k, v in result.items()
        if k not in ["history"] and not isinstance(v, pd.DataFrame)
    }
    with open(path, "w") as f:
        json.dump(serializable, f, indent=2)
