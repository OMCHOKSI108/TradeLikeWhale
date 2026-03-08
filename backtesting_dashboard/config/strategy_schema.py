from typing import Dict, Any, List, Tuple
import itertools
import json
import numpy as np


# --------------------------------------------------------------------------------------
# Canonical strategy.json schema (institutional-grade)
# --------------------------------------------------------------------------------------
def default_strategy_template() -> Dict[str, Any]:
    """Return the full canonical strategy structure with default values."""
    return {
        "strategy_info": {
            "name": "MA_Cross_ATR",
            "description": "Moving average crossover with ATR-based stop-loss/take-profit",
            "version": "1.0",
            "author": "Quant Engine",
            "created_at": "2026-02-14T00:00:00Z",
            "asset_class": "FX",
            "timeframe": "1min",
            "symbols": ["EURUSD"],
        },
        "parameters": {
            # Strategy logic parameters (optimizable)
            "fast_ma": {"value": 10, "optimize": True, "range": [5, 50], "step": 1},
            "slow_ma": {"value": 30, "optimize": True, "range": [20, 200], "step": 1},
            "atr_period": {"value": 14, "optimize": True, "range": [5, 50], "step": 1},
            "atr_multiplier_sl": {"value": 2.0, "optimize": True, "range": [0.5, 5.0], "step": 0.1},
            "atr_multiplier_tp": {"value": 4.0, "optimize": True, "range": [1.0, 10.0], "step": 0.1},
            "signal_smoothing": {"value": 1, "optimize": True, "range": [1, 5], "step": 1},
            "entry_delay_bars": {"value": 0, "optimize": False, "range": [0, 5], "step": 1},
            "exit_on_signal": {"value": True, "optimize": True, "range": [True, False], "step": None},
            "partial_tp_enabled": {"value": False, "optimize": True, "range": [True, False], "step": None},
            "partial_tp_ratio": {"value": 0.5, "optimize": True, "range": [0.2, 0.8], "step": 0.1},
            "partial_tp_atr_mult": {"value": 2.0, "optimize": True, "range": [1.0, 5.0], "step": 0.1},
            # Risk management (optimizable)
            "max_position_size": {"value": 1.0, "optimize": True, "range": [0.1, 5.0], "step": 0.1},
            "risk_per_trade": {"value": 0.02, "optimize": True, "range": [0.005, 0.1], "step": 0.005},
            "max_daily_loss": {"value": 0.05, "optimize": True, "range": [0.01, 0.2], "step": 0.01},
            "max_consecutive_trades": {"value": 5, "optimize": True, "range": [1, 20], "step": 1},
            "equity_risk_stop": {"value": 0.15, "optimize": True, "range": [0.05, 0.5], "step": 0.01},
            # Execution model (NOT optimizable)
            "spread": {"value": 0.0002, "optimize": False, "range": None, "step": None},
            "commission": {"value": 0.00007, "optimize": False, "range": None, "step": None},
            "slippage": {"value": 0.0001, "optimize": False, "range": None, "step": None},
            "latency_ms": {"value": 50, "optimize": False, "range": None, "step": None},
            # Data/sampling
            "data_start_offset_days": {"value": 0, "optimize": False, "range": None, "step": None},
            "oos_ratio": {"value": 0.2, "optimize": False, "range": None, "step": None},
            "min_trade_count": {"value": 50, "optimize": False, "range": None, "step": None},
            "bootstrap_samples": {"value": 1000, "optimize": False, "range": None, "step": None},
            "walkforward_windows": {"value": 5, "optimize": False, "range": None, "step": None},
        },
        "optimization_summary": {
            "optimized_parameters": [],
            "search_space_size": 0,
            "optimization_metric": "calmar",
            "iterations": 0,
            "convergence_score": 0.0,
            "early_stopped": False,
            "best_score": 0.0,
        },
        "in_sample_performance": {},
        "out_of_sample_performance": {},
        "risk_analysis": {},
        "monte_carlo_analysis": {},
        "portfolio_metrics": {},
        "execution_model": {
            "spread": 0.0002,
            "commission": 0.00007,
            "slippage": 0.0001,
            "latency_ms": 50,
            "order_type": "market",
            "fill_model": "immediate",
        },
    }


# --------------------------------------------------------------------------------------
# Parameter utilities
# --------------------------------------------------------------------------------------
def extract_values(params: Dict[str, Dict]) -> Dict[str, Any]:
    """Extract only the 'value' field from parameter dict."""
    return {k: v["value"] for k, v in params.items()}


def merge_optimized(base_params: Dict[str, Dict], optimized: Dict[str, Any]) -> Dict[str, Dict]:
    """Merge optimized values back into full parameter dict."""
    merged = {k: v.copy() for k, v in base_params.items()}
    for k, val in optimized.items():
        if k in merged:
            merged[k]["value"] = val
    return merged


def build_search_space(params: Dict[str, Dict]) -> Dict[str, List[Any]]:
    """Generate search space for parameters with optimize=True."""
    space = {}
    for k, p in params.items():
        if p.get("optimize", False):
            r = p["range"]
            step = p["step"]
            if isinstance(r[0], bool):
                space[k] = [True, False]
            elif isinstance(r[0], int):
                space[k] = list(range(r[0], r[1] + 1, step))
            elif isinstance(r[0], float):
                # Use numpy for float ranges
                space[k] = list(np.arange(r[0], r[1] + step/2, step))
    return space


def cartesian_product(space: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
    """Generate all combinations of search space."""
    keys = list(space.keys())
    values = list(space.values())
    combos = list(itertools.product(*values))
    return [dict(zip(keys, combo)) for combo in combos]


def validate_parameters(params: Dict[str, Dict]) -> List[str]:
    """Validate parameter definitions; return list of errors."""
    errors = []
    for k, p in params.items():
        if "value" not in p:
            errors.append(f"{k}: missing 'value'")
        if p.get("optimize", False):
            if "range" not in p or not isinstance(p["range"], (list, tuple)) or len(p["range"]) != 2:
                errors.append(f"{k}: optimize=True requires 'range': [min, max]")
            if "step" not in p:
                errors.append(f"{k}: optimize=True requires 'step'")
    return errors


def load_strategy_template(path: str) -> Dict[str, Any]:
    """Load strategy template from JSON file."""
    with open(path, "r") as f:
        return json.load(f)


def save_strategy(strategy: Dict[str, Any], path: str) -> None:
    """Save strategy dict to JSON file."""
    with open(path, "w") as f:
        json.dump(strategy, f, indent=2)


# --------------------------------------------------------------------------------------
# Example usage
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    tmpl = default_strategy_template()
    print("Default strategy template keys:", list(tmpl.keys()))
    print("Parameters count:", len(tmpl["parameters"]))
    print("Search space size:", len(cartesian_product(build_search_space(tmpl["parameters"]))))
