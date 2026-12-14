"""Stop/target and protective-stop rules for the simple engine.

The breakeven/trailing branch intentionally mirrors
``backend/worker/trading/manage.py`` so a simulated exit cannot be more generous
than the live stop manager.  Everything is a pure function of its arguments.
"""

from __future__ import annotations

import math
from typing import Any


def initial_levels(
    side: str, fill: float, sl_distance: float, tp_distance: float
) -> tuple[float, float]:
    """Place stop and target at fixed distances from the actual fill."""
    direction = 1.0 if side == "BUY" else -1.0
    return fill - direction * sl_distance, fill + direction * tp_distance


def exit_hit(
    side: str, sl: float, tp: float, open_: float, high: float, low: float
) -> tuple[float, str] | None:
    """Return ``(raw_price, reason)`` for the first protective exit.

    A bar that touches both levels is treated as a stop: the simple path never
    assumes the more favourable of two unknown intrabar paths.
    """
    if side == "BUY":
        if open_ <= sl:
            return open_, "STOP"
        if open_ >= tp:
            return open_, "TARGET"
        if low <= sl:
            return sl, "STOP"
        if high >= tp:
            return tp, "TARGET"
        return None
    if open_ >= sl:
        return open_, "STOP"
    if open_ <= tp:
        return open_, "TARGET"
    if high >= sl:
        return sl, "STOP"
    if low <= tp:
        return tp, "TARGET"
    return None


def managed_stop(
    *,
    side: str,
    entry: float,
    current: float,
    price: float,
    atr: float,
    risk: float,
    params: Any,
    point: float,
) -> tuple[float, str | None]:
    """Apply breakeven/ATR trailing exactly like the live stop manager.

    ``price`` is the liquidation-side mark (bid for a long, ask for a short).
    The stop only ever moves in the favourable direction and must improve by the
    strategy's configured step, which prevents sub-tick churn at the broker.
    Return the accepted stop and the mechanism that moved it, if any.
    """
    if risk <= 0 or not (
        getattr(params, "use_breakeven", False) or getattr(params, "use_trailing", False)
    ):
        return current, None
    r_multiple = (price - entry) / risk if side == "BUY" else (entry - price) / risk
    candidate = current
    reason: str | None = None
    if getattr(params, "use_breakeven", False) and r_multiple >= float(params.breakeven_r):
        offset = float(params.breakeven_points) * point
        breakeven = entry + offset if side == "BUY" else entry - offset
        candidate = max(candidate, breakeven) if side == "BUY" else min(candidate, breakeven)
        if candidate != current:
            reason = "SL"
    if (
        getattr(params, "use_trailing", False)
        and r_multiple >= float(params.trail_start_r)
        and atr > 0
    ):
        distance = float(params.trail_atr_mult) * atr
        trail = price - distance if side == "BUY" else price + distance
        updated = max(candidate, trail) if side == "BUY" else min(candidate, trail)
        if updated != candidate:
            reason = "TSL"
        candidate = updated
    step = float(params.trail_step_points) * point
    if side == "BUY":
        if candidate <= current + step or candidate >= price:
            return current, None
    elif candidate >= current - step or candidate <= price:
        return current, None
    return candidate, reason


def bar_atr(row: Any, decision_atr: float) -> float:
    """Return finite positive ATR from decision or prepared candle row."""
    if math.isfinite(decision_atr) and decision_atr > 0:
        return decision_atr
    for column in ("atr", "atr_sl", "luxalgo_atr"):
        value = row.get(column, 0.0) if hasattr(row, "get") else 0.0
        try:
            number = float(value or 0.0)
        except (TypeError, ValueError):
            continue
        if math.isfinite(number) and number > 0:
            return number
    return 0.0


__all__ = ["bar_atr", "exit_hit", "initial_levels", "managed_stop"]
