"""Pure PDHL entry and trailing-stop execution helpers."""

from __future__ import annotations

from research.backtesting.pdhl.params import PdhParams
from strategies.TrendlineBreakTrendVol.python.models import OpenPosition
from strategies.TrendlineBreakTrendVol.python.sizing import size_position


def open_position(
    side: str,
    index: int,
    time: str,
    bar,
    stop_price: float,
    atr: float,
    balance: float,
    params: PdhParams,
    spread: float,
    skipped: list,
) -> OpenPosition | None:
    slip = params.slippage
    entry = bar.ask_open + slip if side == "BUY" else bar.bid_open - slip
    sl = round(float(stop_price), params.digits)
    distance = abs(entry - sl)
    minimum = max(params.min_stop_points * params.point, spread)
    if distance < minimum:
        sl = round(entry - minimum if side == "BUY" else entry + minimum, params.digits)
        distance = minimum
    if distance <= 0:
        skipped.append({"time": time, "side": side, "reason": "invalid stop"})
        return None
    tp = round(
        entry + params.rr * distance if side == "BUY" else entry - params.rr * distance,
        params.digits,
    )
    if (side == "BUY" and not sl < entry < tp) or (side == "SELL" and not tp < entry < sl):
        skipped.append({"time": time, "side": side, "reason": "invalid levels"})
        return None
    volume = size_position(entry, sl, balance, params)
    if volume <= 0:
        skipped.append({"time": time, "side": side, "reason": "zero lot"})
        return None
    margin = volume * params.contract_size * entry / params.leverage
    if margin > balance * params.max_margin_usage:
        skipped.append({"time": time, "side": side, "reason": "margin"})
        return None
    return OpenPosition(
        side=side, entry_time=time, entry_price=entry, volume=volume, sl=sl, tp=tp,
        atr=atr, entry_bar=index, initial_risk=distance, sl_initial=sl,
        risk_money=distance * params.contract_size * volume,
    )


def update_trailing(pos: OpenPosition, bar, params: PdhParams) -> None:
    """Lock 50% of the best profit, ratcheting the stop one way only."""
    r_unit = abs(pos.tp - pos.entry_price) / params.rr
    if r_unit <= 0:
        return
    mark = bar.bid_close if pos.side == "BUY" else bar.ask_close
    profit = (mark - pos.entry_price) if pos.side == "BUY" else (pos.entry_price - mark)
    if profit < params.trail_trigger_r * r_unit:
        return
    lock = profit * params.trail_lock
    candidate = pos.entry_price + lock if pos.side == "BUY" else pos.entry_price - lock
    candidate = round(candidate, params.digits)
    if pos.side == "BUY":
        if candidate <= pos.sl:
            return
        pos.sl = min(candidate, round(pos.tp - params.point, params.digits))
    else:
        if candidate >= pos.sl:
            return
        pos.sl = max(candidate, round(pos.tp + params.point, params.digits))
