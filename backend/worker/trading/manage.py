"""Protective stop management for live positions.

Breakeven and ATR trailing are part of the strategy's edge, but they must run
against the *broker's* position, not the backtest's. Management is bar-driven
and only moves a stop in the favourable direction, so a bad read can never
loosen risk.
"""

import logging

from backend.shared.persistence.state import read_state, write_state

logger = logging.getLogger(__name__)


def _state_key(ticket) -> str:
    return f"manage:{ticket}"


def _round(value, digits):
    return round(value, digits) if digits else round(value, 8)


def manage_positions(runtime, symbol, decision, quote):
    """Move breakeven/trailing stops for one symbol's open positions."""
    params = decision.get("params")
    if params is None:
        return
    atr = float(decision.get("atr") or 0.0)
    meta = runtime.metadata.get(symbol, {})
    digits = int(meta.get("digits", 0) or 0)
    point = float(meta.get("point", 0) or 0)
    positions = [p for p in runtime.broker.positions() if p["symbol"] == symbol]
    for position in positions:
        ticket = str(position["ticket"])
        entry = float(position.get("open_price") or position.get("price") or 0)
        sl = float(position.get("sl") or 0)
        tp = float(position.get("tp") or 0)
        side = position["type"]
        if entry <= 0 or tp <= 0:
            continue
        state = read_state(_state_key(ticket))
        if not state:
            if sl <= 0:
                continue
            risk = abs(entry - sl)
            if risk <= 0:
                continue
            state = {"entry": entry, "risk": risk, "sl": sl, "side": side}
            write_state(_state_key(ticket), state)
        risk = float(state.get("risk") or 0)
        if risk <= 0:
            continue

        if side == "BUY":
            price = float(quote["bid"])
            r_multiple = (price - entry) / risk
        else:
            price = float(quote["ask"])
            r_multiple = (entry - price) / risk

        new_sl = sl
        if params.use_breakeven and r_multiple >= params.breakeven_r:
            offset = params.breakeven_points * point
            breakeven = entry + offset if side == "BUY" else entry - offset
            if side == "BUY" and (new_sl <= 0 or breakeven > new_sl):
                new_sl = breakeven
            if side == "SELL" and (new_sl <= 0 or breakeven < new_sl):
                new_sl = breakeven

        if params.use_trailing and r_multiple >= params.trail_start_r and atr > 0:
            distance = params.trail_atr_mult * atr
            if side == "BUY":
                candidate = price - distance
                if new_sl <= 0 or candidate > new_sl:
                    new_sl = candidate
            else:
                candidate = price + distance
                if new_sl <= 0 or candidate < new_sl:
                    new_sl = candidate

        if new_sl <= 0:
            continue
        # Only act on a material improvement: don't spam the broker with
        # sub-tick rewrites, and never move a stop against the position.
        step = params.trail_step_points * point
        if side == "BUY":
            if sl > 0 and new_sl <= sl + step:
                continue
            if new_sl >= price:
                continue
        else:
            if sl > 0 and new_sl >= sl - step:
                continue
            if new_sl <= price:
                continue

        new_sl = _round(new_sl, digits)
        try:
            runtime.broker.modify(ticket, new_sl, tp)
        except Exception as error:  # never let one position stop the tick
            runtime.last_error = f"Stop update failed for {symbol}: {error}"
            logger.warning("Stop update failed for %s ticket %s: %s", symbol, ticket, error)
            continue
        state["sl"] = new_sl
        write_state(_state_key(ticket), state)
