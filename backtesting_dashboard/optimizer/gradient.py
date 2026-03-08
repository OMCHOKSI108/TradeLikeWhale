import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple

from ..config.strategy_schema import cartesian_product


# --------------------------------------------------------------------------------------
# Gradient-style local search
# --------------------------------------------------------------------------------------
def gradient_style_search(
    search_space: Dict[str, List[Any]],
    objective: Callable,
    n_iter: int = 1000,
    seed: int = None,
    step_factor: float = 0.1,
) -> Tuple[Dict[str, Any], float, List[Dict]]:
    """
    Simple gradient-style local search:
    - Start from random point
    - Perturb each parameter by step_factor * range
    - Accept if improves
    """
    rng = np.random.default_rng(seed)
    # Random start
    current = {k: rng.choice(v) for k, v in search_space.items()}
    current_score = objective(current)
    best_params = current.copy()
    best_score = current_score
    history = [{"iteration": 0, "score": current_score, "params": current.copy()}]
    for i in range(1, n_iter):
        improved = False
        for k, values in search_space.items():
            if len(values) < 2:
                continue
            # Compute step size
            if isinstance(values[0], (int, float)):
                step = (max(values) - min(values)) * step_factor
                # Perturb up/down
                for direction in [-1, 1]:
                    neighbor = current.copy()
                    new_val = neighbor[k] + direction * step
                    # Clip to bounds
                    new_val = np.clip(new_val, min(values), max(values))
                    # Snap to nearest allowed value
                    neighbor[k] = min(values, key=lambda x: abs(x - new_val))
                    score = objective(neighbor)
                    history.append({"iteration": i, "score": score, "params": neighbor.copy()})
                    if score > current_score:
                        current = neighbor
                        current_score = score
                        improved = True
                        if score > best_score:
                            best_params = neighbor.copy()
                            best_score = score
        if not improved:
            # Random restart
            current = {k: rng.choice(v) for k, v in search_space.items()}
            current_score = objective(current)
            history.append({"iteration": i, "score": current_score, "params": current.copy()})
    return best_params, best_score, history
