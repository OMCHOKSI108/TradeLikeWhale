"""Validate fixed-lot intents without silently rounding risk upward."""

import math


def validate_order(
    side: str,
    price: float,
    sl: float,
    tp: float,
    volume: float,
    minimum: float,
    maximum: float,
    step: float,
) -> float:
    values = (price, sl, tp, volume, minimum, maximum, step)
    if not all(math.isfinite(value) and value > 0 for value in values):
        raise ValueError("Order values must be positive and finite")
    if side not in {"BUY", "SELL"}:
        raise ValueError("Unsupported order direction")
    if side == "BUY" and not sl < price < tp:
        raise ValueError("BUY requires stop < entry < target")
    if side == "SELL" and not tp < price < sl:
        raise ValueError("SELL requires target < entry < stop")
    if not minimum <= volume <= maximum:
        raise ValueError("Volume is outside broker limits")
    if not math.isclose(volume / step, round(volume / step), abs_tol=1e-8):
        raise ValueError("Volume does not match broker step")
    return volume
