"""Lot sizing helpers shared by the simulator and its unit tests."""

import math


def floor_step(value: float, step: float) -> float:
    """Round a volume down to a broker step without ever rounding risk upward."""
    if not math.isfinite(value) or value <= 0 or not math.isfinite(step) or step <= 0:
        return 0.0
    steps = math.floor((value + 1e-12) / step)
    return round(steps * step, 10)


def clamp_volume(
    value: float, *, step: float, minimum: float, maximum: float
) -> float:
    """Floor to the lot step, cap at the maximum, and refuse below-minimum sizes."""
    value = floor_step(min(value, maximum), step)
    if value < minimum:
        return 0.0
    return value


def risk_volume(
    equity: float,
    risk_percent: float,
    stop_distance: float,
    contract_size: float,
    *,
    step: float,
    minimum: float,
    maximum: float,
) -> float:
    """Volume such that a stop-out loses ``risk_percent`` of equity, rounded down."""
    denominator = stop_distance * contract_size
    if not math.isfinite(denominator) or denominator <= 0:
        return 0.0
    if not math.isfinite(equity) or equity <= 0 or not 0 < risk_percent <= 1:
        return 0.0
    return clamp_volume(
        equity * risk_percent / denominator,
        step=step,
        minimum=minimum,
        maximum=maximum,
    )


def fixed_volume(
    lot: float, *, step: float, minimum: float, maximum: float
) -> float:
    return clamp_volume(lot, step=step, minimum=minimum, maximum=maximum)


def stop_distance(atr: float, multiplier: float) -> float:
    if not math.isfinite(atr) or atr <= 0 or multiplier <= 0:
        return 0.0
    return atr * multiplier
