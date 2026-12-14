"""Position fill, exit, funding, and trailing helpers for monthly runs."""

from __future__ import annotations

from typing import Any

from backtester.simple.costs import CostProfile
from backtester.simple.fills import mark_price, open_position, volume_for
from backtester.simple.ledger import OpenPosition, close_position, completed_days, usd_factor
from backtester.simple.models import EngineSettings, PendingOrder
from backtester.simple.stops import exit_hit, managed_stop
from backtester.simple.trades import SimpleTrade


def fill_pending(
    pending: PendingOrder,
    *,
    open_: float,
    time: str,
    bar: int,
    balance: float,
    costs: CostProfile,
    settings: EngineSettings,
) -> tuple[OpenPosition | None, float, bool]:
    fill = costs.fill_price(pending.side, open_, entering=True)
    volume = volume_for(
        settings, balance, pending.sl_distance, costs, entry_price=fill, side=pending.side
    )
    margin = (
        volume
        * settings.contract.size
        * fill
        / settings.contract.leverage
        * usd_factor(settings.contract, fill)
        if volume > 0
        else 0.0
    )
    if volume <= 0 or margin > balance:
        return None, balance, True
    position = open_position(
        side=pending.side,
        raw_price=open_,
        fill=fill,
        volume=volume,
        time=time,
        bar=bar,
        sl_distance=pending.sl_distance,
        tp_distance=pending.tp_distance,
        costs=costs,
        settings=settings,
    )
    return position, balance - position.entry_commission - position.entry_gst, False


def close_trade(
    position: OpenPosition,
    *,
    raw_exit: float,
    time: str,
    bar: int,
    reason: str,
    balance: float,
    costs: CostProfile,
    settings: EngineSettings,
    number: int,
) -> tuple[SimpleTrade, float, int]:
    trade, cash = close_position(
        position,
        raw_exit=raw_exit,
        time=time,
        bar=bar,
        reason=reason,
        costs=costs,
        settings=settings,
        trade_number=number,
    )
    return trade, max(0.0, balance + cash), number + 1


def step_open_position(
    position: OpenPosition,
    *,
    open_: float,
    high: float,
    low: float,
    close: float,
    time: str,
    bar: int,
    last: int,
    atr: float,
    params: Any,
    balance: float,
    costs: CostProfile,
    settings: EngineSettings,
    number: int,
    trades: list[SimpleTrade],
) -> tuple[OpenPosition | None, float, float, int]:
    hit = exit_hit(position.side, position.sl, position.tp, open_, high, low)
    if hit is not None:
        reason = "TP" if hit[1] == "TARGET" else position.stop_reason
        trade, balance, number = close_trade(
            position,
            raw_exit=hit[0],
            time=time,
            bar=bar,
            reason=reason,
            balance=balance,
            costs=costs,
            settings=settings,
            number=number,
        )
        trades.append(trade)
        return None, balance, close, number
    if bar == last:
        trade, balance, number = close_trade(
            position,
            raw_exit=close,
            time=time,
            bar=bar,
            reason="END_OF_MONTH",
            balance=balance,
            costs=costs,
            settings=settings,
            number=number,
        )
        trades.append(trade)
        return None, balance, close, number
    days = completed_days(position.funding_last, time)
    if days:
        position.funding += costs.funding(position.quantity, days)
        position.funding_last = time
    mark = mark_price(position.side, close, costs)
    previous_sl = position.sl
    position.sl, stop_reason = managed_stop(
        side=position.side,
        entry=position.entry_fill,
        current=position.sl,
        price=mark,
        atr=atr,
        risk=position.risk,
        params=params,
        point=settings.contract.point,
    )
    if position.sl != previous_sl and stop_reason == "TSL":
        position.stop_reason = stop_reason
    return position, balance, mark, number


__all__ = ["close_trade", "fill_pending", "step_open_position"]
