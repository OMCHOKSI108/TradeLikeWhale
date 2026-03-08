import itertools
from typing import Dict, Any, List, Tuple

import numpy as np
import pandas as pd

from ..config.strategy_schema import cartesian_product


# --------------------------------------------------------------------------------------
# Grid search
# --------------------------------------------------------------------------------------
def grid_search(
    search_space: Dict[str, List[Any]],
    objective: Callable,
    max_iterations: int = None,
) -> Tuple[Dict[str, Any], float, List[Dict]]:
    """Exhaustive grid search."""
    combos = cartesian_product(search_space)
    if max_iterations:
        combos = combos[:max_iterations]
    best_params = None
    best_score = -np.inf
    history = []
    for i, combo in enumerate(combos):
        score = objective(combo)
        history.append({"iteration": i, "score": score, "params": combo})
        if score > best_score:
            best_score = score
            best_params = combo
    return best_params, best_score, history
