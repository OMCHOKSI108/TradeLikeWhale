from .grid import grid_search
from .random import random_search
from .gradient import gradient_style_search
from ..config.strategy_schema import extract_values, merge_optimized, build_search_space, cartesian_product

# Objective factory and main optimize function to be added here
def objective_factory(backtest_func, df_is, df_oos, metric="calmar", minimize=False):
    """Return an objective function for optimization."""
    def objective(params):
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
