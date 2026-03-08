import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple

from ..config.strategy_schema import cartesian_product


# --------------------------------------------------------------------------------------
# Random search
# --------------------------------------------------------------------------------------
def random_search(
    search_space: Dict[str, List[Any]],
    objective: Callable,
    n_iter: int = 1000,
    seed: int = None,
) -> Tuple[Dict[str, Any], float, List[Dict]]:
    """Random sampling from search space."""
    rng = np.random.default_rng(seed)
    best_params = None
    best_score = -np.inf
    history = []
    for i in range(n_iter):
        combo = {k: rng.choice(v) for k, v in search_space.items()}
        score = objective(combo)
        history.append({"iteration": i, "score": score, "params": combo})
        if score > best_score:
            best_score = score
            best_params = combo
    return best_params, best_score, history
