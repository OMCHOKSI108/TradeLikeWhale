"""Order entry/exit accounting for the trendline simulation.

Two execution profiles share this module:

* legacy  - fractional sizing, ``max_margin_usage`` cap. Used by the stored
  research runs so they stay reproducible byte for byte.
* live    - ``params.exact_lot_sizing``. Lot step, min-lot risk guardrail,
  explicit margin level and a portfolio-wide simultaneous risk cap, plus
  commission inside the risk number.
"""

from strategies.TrendlineBreakTrendVol.python import broker
from strategies.TrendlineBreakTrendVol.python.models import OpenPosition, Trade
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.sizing import size_exact, size_position
from strategies.TrendlineBreakTrendVol.python.stops import entry_stop


def open_position(
    side: str,
    index: int,
    entry_time: str,
    bar,
    pending: dict,
    balance: float,
    params: TrendlineParams,
    spread: float,
    skipped: list,
    *,
    equity: float | None = None,
    used_margin: float = 0.0,
    open_risk: float = 0.0,
) -> OpenPosition | None:
    equity = balance if equity is None else equity
    buy = side == "BUY"
    raw = bar.ask_open if buy else bar.bid_open
    slip = broker.adverse_slippage(raw, params)
    entry = raw + slip if buy else raw - slip
    sl = entry_stop(entry, side, pending, params, spread)
    if sl is None:
        skipped.append({"time": entry_time, "side": side, "reason": "invalid stop"})
        return None
    sl = round(sl, params.digits)
    distance = abs(entry - sl)
    tp = entry + params.rr * distance if buy else entry - params.rr * distance
    tp = round(tp, params.digits)
    if (buy and not sl < entry < tp) or (not buy and not tp < entry < sl):
        skipped.append({"time": entry_time, "side": side, "reason": "invalid levels"})
        return None

    if params.exact_lot_sizing:
        decision = size_exact(entry, sl, equity, params)
        if not decision.ok:
            skipped.append(
                {"time": entry_time, "side": side, "reason": decision.reason or "zero lot"}
            )
            return None
        volume, risk_money = decision.volume, decision.risk_money
    else:
        volume = size_position(entry, sl, balance, params)
        if volume <= 0:
            skipped.append({"time": entry_time, "side": side, "reason": "zero lot"})
            return None
        risk_money = distance * params.contract_size * volume

    margin = broker.required_margin(entry, volume, params)
    if params.exact_lot_sizing:
        if not broker.margin_allows(equity, used_margin, margin, params):
            skipped.append({"time": entry_time, "side": side, "reason": "margin_level"})
            return None
        if not broker.portfolio_risk_allows(equity, open_risk, risk_money, params):
            skipped.append({"time": entry_time, "side": side, "reason": "portfolio_risk"})
            return None
    elif margin > balance * params.max_margin_usage:
        skipped.append({"time": entry_time, "side": side, "reason": "margin"})
        return None

    return OpenPosition(
        side=side,
        entry_time=entry_time,
        entry_price=entry,
        volume=volume,
        sl=sl,
        tp=tp,
        atr=pending["atr_trail"],
        entry_bar=index,
        initial_risk=distance,
        sl_initial=sl,
        risk_money=risk_money,
        symbol=params.symbol,
        margin=margin,
        initial_volume=volume,
        entry_cost=broker.round_turn_commission_per_lot(params, entry) * volume,
    )


def close_position(
    pos: OpenPosition,
    price: float,
    time: str,
    reason: str,
    bar_index: int,
    balance: float,
    params: TrendlineParams,
    *,
    volume: float | None = None,
) -> tuple[Trade, float]:
    """Close all or part of ``pos`` at ``price`` and return (trade, balance).

    ``volume`` lets the partial-close path book one leg without mutating the
    caller's position; the caller decrements ``pos.volume`` itself.
    """
    lots = pos.volume if volume is None else volume
    slip = broker.adverse_slippage(price, params)
    fill = price - slip if pos.side == "BUY" else price + slip
    direction = 1.0 if pos.side == "BUY" else -1.0
    points = (fill - pos.entry_price) * direction / params.point
    gross = (fill - pos.entry_price) * direction * params.contract_size * lots
    commission = broker.round_turn_commission_per_lot(params, fill) * lots
    net = gross - commission
    risk = abs(pos.entry_price - pos.sl_initial) * params.contract_size * (
        pos.initial_volume or lots
    )
    trade = Trade(
        side=pos.side,
        entry_time=pos.entry_time,
        exit_time=time,
        entry_price=pos.entry_price,
        exit_price=fill,
        volume=lots,
        sl_initial=pos.sl_initial,
        tp=pos.tp,
        exit_reason=reason,
        bars_held=bar_index - pos.entry_bar,
        gross_pnl=gross,
        commission=commission,
        net_pnl=net,
        r_multiple=net / risk if risk > 0 else 0.0,
        balance_after=balance + net,
        symbol=pos.symbol or params.symbol,
        partial=volume is not None and lots < (pos.initial_volume or pos.volume),
        points=points,
    )
    return trade, balance + net


__all__ = ["close_position", "open_position"]
