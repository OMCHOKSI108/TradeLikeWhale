"""Pure MT5 order-normalization policies."""

from __future__ import annotations

import math
from typing import Any


def step_round(value: float, step: float, minimum: float, maximum: float) -> float:
    """Normalize broker volume to its min/max/step constraints."""
    step = float(step or 0.01)
    minimum = float(minimum or step)
    maximum = float(maximum or value)
    value = max(minimum, min(maximum, float(value)))
    normalized = math.floor((value - minimum) / step + 1e-9) * step + minimum
    return round(max(minimum, min(maximum, normalized)), 8)


def filling_mode(mt5: Any, info: Any) -> Any:
    """Select the first supported broker filling mode from the symbol bitmask."""
    mask = int(info.filling_mode or 0)
    if mask & 1:
        return mt5.ORDER_FILLING_FOK
    if mask & 2:
        return mt5.ORDER_FILLING_IOC
    return mt5.ORDER_FILLING_RETURN
