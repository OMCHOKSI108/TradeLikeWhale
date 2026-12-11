"""Execution pass for one timestamp group in a portfolio simulation."""

from __future__ import annotations

from collections.abc import Callable

from strategies.TrendlineBreakTrendVol.python.execution import close_position, open_position
from strategies.TrendlineBreakTrendVol.python.simulate import _Bar, _maybe_partial
from strategies.TrendlineBreakTrendVol.python.stops import resolve_exit, update_trailing


def process_group(
    group: list[tuple[int, str, int]],
    states: dict,
    breaker,
    skipped: list[dict],
    trades: list,
    balance: float,
    equity_now: Callable[[], float],
    used_margin: Callable[[], float],
    open_risk: Callable[[], float],
) -> float:
    for _timestamp, symbol, index in group:
        state = states[symbol]
        bar = _Bar(index, state.arrays)
        spread = state.arrays["ask_open"][index] - state.arrays["open"][index]
        time_label = state.signals["times"][index]
        blocked = bool(state.signals["weekday"][index] in state.params.no_trade_weekdays)
        if state.pending is not None and state.position is None:
            side = state.pending["side"]
            if blocked:
                skipped.append({"time": time_label, "symbol": symbol, "side": side, "reason": "no-trade day"})
            elif breaker.paused:
                skipped.append({"time": time_label, "symbol": symbol, "side": side, "reason": "circuit_breaker"})
            elif state.params.max_spread_points > 0 and spread > state.params.max_spread_points * state.params.point:
                skipped.append({"time": time_label, "symbol": symbol, "side": side, "reason": "spread"})
            else:
                state.position = open_position(
                    side, index, time_label, bar, state.pending, balance, state.params, spread,
                    skipped, equity=equity_now(), used_margin=used_margin(), open_risk=open_risk(),
                )
            state.pending = None
        pos = state.position
        if pos is not None:
            hit = resolve_exit(pos, bar)
            if hit is not None:
                trade, balance = close_position(pos, hit[1], time_label, hit[0], index, balance, state.params)
                trades.append(trade)
                state.position = None
                pos = None
            elif index == state.last_index:
                close_px = bar.bid_close if pos.side == "BUY" else bar.ask_close
                trade, balance = close_position(pos, close_px, time_label, "END", index, balance, state.params)
                trades.append(trade)
                state.position = None
                pos = None
            else:
                trade = None
        if pos is not None and state.params.partial_close_r > 0 and not pos.partial_done:
            leg = _maybe_partial(pos, bar, index, time_label, state.params, balance)
            if leg is not None:
                trades.append(leg)
                balance += leg.net_pnl
        if pos is not None:
            update_trailing(
                pos, bar, state.params,
                state.arrays["ask_close"][index] - state.arrays["close"][index],
                float(state.signals["atr_trail"][index]),
            )
            state.mark = bar.bid_close if pos.side == "BUY" else bar.ask_close
        else:
            state.mark = bar.close
    return balance
