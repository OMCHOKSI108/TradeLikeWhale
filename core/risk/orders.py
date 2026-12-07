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
    values = (price, volume, minimum, maximum, step)
    if not all(math.isfinite(value) and value > 0 for value in values):
        raise ValueError("Order values must be positive and finite")
    if not all(math.isfinite(value) and value >= 0 for value in (sl, tp)):
        raise ValueError("Stop loss and take profit must be finite and non-negative")
    if side not in {"BUY", "SELL"}:
        raise ValueError("Unsupported order direction")
    # 0 means "not set": a manual market order may skip either or both stops.
    if side == "BUY":
        if sl and sl >= price:
            raise ValueError("BUY stop loss must be below entry")
        if tp and tp <= price:
            raise ValueError("BUY take profit must be above entry")
    if side == "SELL":
        if sl and sl <= price:
            raise ValueError("SELL stop loss must be above entry")
        if tp and tp >= price:
            raise ValueError("SELL take profit must be below entry")
    if not minimum <= volume <= maximum:
        raise ValueError("Volume is outside broker limits")
    if not math.isclose(volume / step, round(volume / step), abs_tol=1e-8):
        raise ValueError("Volume does not match broker step")
    return volume
