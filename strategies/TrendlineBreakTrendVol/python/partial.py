"""Partial-close execution policy shared by trendline simulators."""

from __future__ import annotations

import math

from strategies.TrendlineBreakTrendVol.python.execution import close_position
from strategies.TrendlineBreakTrendVol.python.models import OpenPosition, Trade


def maybe_partial(
    pos: OpenPosition, bar, index: int, time: str, params, balance: float
) -> Trade | None:
    r_unit = abs(pos.tp - pos.entry_price) / params.rr
    if r_unit <= 0:
        return None
    trigger = (
        pos.entry_price + params.partial_close_r * r_unit
        if pos.side == "BUY"
        else pos.entry_price - params.partial_close_r * r_unit
    )
    reached = bar.bid_high >= trigger if pos.side == "BUY" else bar.ask_low <= trigger
    if not reached:
        return None
    step = params.lot_step
    want = pos.volume * params.partial_close_fraction
    lots = math.floor(want / step + 1e-9) * step
    lots = min(lots, pos.volume - params.lot_min)
    if lots < params.lot_min:
        pos.partial_done = True
        return None
    trade, _ = close_position(
        pos, trigger, time, "PARTIAL", index, balance, params, volume=round(lots, 8)
    )
    pos.volume = round(pos.volume - lots, 8)
    pos.partial_done = True
    if params.use_breakeven:
        be = pos.entry_price
        pos.sl = max(pos.sl, be) if pos.side == "BUY" else min(pos.sl, be)
    return trade
