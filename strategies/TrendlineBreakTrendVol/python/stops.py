"""Stop placement, intrabar exits and breakeven/trailing updates."""

import math

from strategies.TrendlineBreakTrendVol.python.models import OpenPosition
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


def entry_stop(
    entry: float, side: str, signal: dict, params: TrendlineParams, spread: float
) -> float | None:
    buf = params.buffer
    if params.sl_mode == "swing":
        sl = signal["last_pl"] - buf if side == "BUY" else signal["last_ph"] + buf
    elif params.sl_mode == "candle":
        sl = signal["candle_low"] - buf if side == "BUY" else signal["candle_high"] + buf
    else:
        sl = 0.0
    invalid = sl <= 0 or (side == "BUY" and sl >= entry) or (side == "SELL" and sl <= entry)
    if params.sl_mode == "atr" or invalid:
        atr = signal["atr_sl"]
        if not math.isfinite(atr) or atr <= 0:
            return None
        sl = entry - params.sl_atr_mult * atr if side == "BUY" else entry + params.sl_atr_mult * atr
    distance = abs(entry - sl)
    minimum = max(params.min_stop_points * params.point, spread)
    if distance < minimum:
        sl = entry - minimum if side == "BUY" else entry + minimum
        distance = minimum
    if params.max_risk_atr > 0 and signal["atr_sl"] > 0:
        if distance > params.max_risk_atr * signal["atr_sl"]:
            return None
    return round(sl, params.digits)


def resolve_exit(pos: OpenPosition, bar) -> tuple[str, float] | None:
    stop = pos.stop_reason
    if pos.side == "BUY":
        if bar.bid_open <= pos.sl:
            return stop, bar.bid_open
        if bar.bid_open >= pos.tp:
            return "TP", bar.bid_open
        if bar.bid_low <= pos.sl:
            return stop, pos.sl
        if bar.bid_high >= pos.tp:
            return "TP", pos.tp
    else:
        if bar.ask_open >= pos.sl:
            return stop, bar.ask_open
        if bar.ask_open <= pos.tp:
            return "TP", bar.ask_open
        if bar.ask_high >= pos.sl:
            return stop, pos.sl
        if bar.ask_low <= pos.tp:
            return "TP", pos.tp
    return None


def update_trailing(
    pos: OpenPosition, bar, params: TrendlineParams, spread: float, atr: float
) -> None:
    if not params.use_breakeven and not params.use_trailing:
        return
    r_unit = abs(pos.tp - pos.entry_price) / params.rr
    if r_unit <= 0:
        return
    profit = (
        (bar.bid_close - pos.entry_price)
        if pos.side == "BUY"
        else (pos.entry_price - bar.ask_close)
    )
    new_sl = pos.sl
    trailed = False
    if params.use_breakeven and profit >= params.breakeven_r * r_unit:
        be = (
            pos.entry_price + params.breakeven_buffer
            if pos.side == "BUY"
            else pos.entry_price - params.breakeven_buffer
        )
        new_sl = max(new_sl, be) if pos.side == "BUY" else min(new_sl, be)
    if params.use_trailing and atr > 0 and profit >= params.trail_start_r * r_unit:
        trail = (
            bar.bid_close - params.trail_atr_mult * atr
            if pos.side == "BUY"
            else bar.ask_close + params.trail_atr_mult * atr
        )
        updated = max(new_sl, trail) if pos.side == "BUY" else min(new_sl, trail)
        if updated != new_sl:
            trailed = True
        new_sl = updated
    minimum = max(params.min_stop_points * params.point, spread)
    if pos.side == "BUY":
        new_sl = min(new_sl, bar.bid_close - minimum)
    else:
        new_sl = max(new_sl, bar.ask_close + minimum)
    new_sl = round(new_sl, params.digits)
    if pos.side == "BUY":
        improved = new_sl - pos.sl
        if bar.bid_close - new_sl < minimum:
            return
    else:
        improved = pos.sl - new_sl
        if new_sl - bar.ask_close < minimum:
            return
    if improved <= 0 or (pos.sl != 0 and improved < params.trail_step):
        return
    pos.sl = new_sl
    if trailed:
        pos.stop_reason = "TSL"
