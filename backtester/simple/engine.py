"""Bar-by-bar simple engine: closed-bar signal, next-open fill, real costs.

Order of events on bar ``i``:

1. read the decision for bar ``i`` (closed bar);
2. fill an order queued at ``i-1`` at ``open[i]`` (never the signal close);
3. evaluate protective exits intrabar (stop first if both levels are touched);
4. close at the last bar's close when data ends;
5. accrue funding and update breakeven/trailing at the close;
6. snapshot equity;
7. queue a decision for ``i+1``.

The engine never imports a broker and never sees a future row.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from backtester.simple.costs import CostProfile
from backtester.simple.decision import Decider
from backtester.simple.fills import mark_price, open_position, volume_for
from backtester.simple.ledger import OpenPosition, close_position, completed_days, stamp, unrealized
from backtester.simple.models import EngineSettings, PendingOrder, SimpleResult
from backtester.simple.stops import exit_hit, managed_stop
from backtester.simple.trades import SimpleTrade


def _equity(
    balance: float, position: OpenPosition | None, mark: float, settings: EngineSettings
) -> float:
    if position is None:
        return balance
    return balance + unrealized(position, mark, settings.contract) - position.funding


def _reject(rejections: list[dict[str, Any]], time: str, bar: int, side: str, reason: str) -> None:
    rejections.append({"time": time, "bar": bar, "side": side, "reason": reason})


def run_simple(
    prepared: pd.DataFrame, decider: Decider, settings: EngineSettings, costs: CostProfile
) -> SimpleResult:
    if settings.sizing_mode not in {"fixed", "risk_percent"}:
        raise ValueError("sizing_mode must be fixed or risk_percent")
    if len(prepared) <= settings.min_history + 1:
        raise ValueError(f"Need more than {settings.min_history + 1} bars; got {len(prepared)}")
    balance = float(settings.initial_balance)
    position: OpenPosition | None = None
    pending: PendingOrder | None = None
    trades: list[SimpleTrade] = []
    snapshots: list[dict[str, Any]] = []
    rejections: list[dict[str, Any]] = []
    signals = {"BUY": 0, "SELL": 0, "HOLD": 0}
    last = len(prepared) - 1

    for i in range(len(prepared)):
        row = prepared.iloc[i]
        time = stamp(row["ts"])
        open_, high, low, close = (float(row[key]) for key in ("open", "high", "low", "close"))
        decision = decider.at(prepared, i)
        signals[decision.action] = signals.get(decision.action, 0) + 1

        if pending is not None:
            if position is not None and position.side != pending.side:
                trade, cash = close_position(
                    position,
                    raw_exit=open_,
                    time=time,
                    bar=i,
                    reason="SIGNAL",
                    costs=costs,
                    settings=settings,
                    trade_number=len(trades) + 1,
                )
                balance += cash
                trades.append(trade)
                position = None
            if position is None:
                volume = volume_for(settings, balance, pending.sl_distance)
                fill = costs.fill_price(pending.side, open_, entering=True)
                margin = (
                    volume * settings.contract.size * fill / settings.contract.leverage
                    if volume > 0
                    else 0.0
                )
                if volume <= 0:
                    _reject(rejections, time, i, pending.side, "volume_below_minimum")
                elif margin > balance:
                    _reject(rejections, time, i, pending.side, "insufficient_margin")
                else:
                    position = open_position(
                        side=pending.side,
                        raw_price=open_,
                        fill=fill,
                        volume=volume,
                        time=time,
                        bar=i,
                        sl_distance=pending.sl_distance,
                        tp_distance=pending.tp_distance,
                        costs=costs,
                        settings=settings,
                    )
                    balance -= position.entry_commission
            pending = None

        if position is not None:
            hit = exit_hit(position.side, position.sl, position.tp, open_, high, low)
            if hit is not None:
                trade, cash = close_position(
                    position,
                    raw_exit=hit[0],
                    time=time,
                    bar=i,
                    reason=hit[1],
                    costs=costs,
                    settings=settings,
                    trade_number=len(trades) + 1,
                )
                balance += cash
                trades.append(trade)
                position = None

        if position is not None and i == last:
            trade, cash = close_position(
                position,
                raw_exit=close,
                time=time,
                bar=i,
                reason="END_OF_DATA",
                costs=costs,
                settings=settings,
                trade_number=len(trades) + 1,
            )
            balance += cash
            trades.append(trade)
            position = None

        if position is not None:
            days = completed_days(position.funding_last, time)
            if days:
                position.funding += costs.funding(position.quantity, days)
                position.funding_last = time
            mark = mark_price(position.side, close, costs)
            position.sl = managed_stop(
                side=position.side,
                entry=position.entry_fill,
                current=position.sl,
                price=mark,
                atr=decision.atr,
                risk=position.risk,
                params=getattr(decider, "params", None),
                point=settings.contract.point,
            )
        else:
            mark = close

        equity = _equity(balance, position, mark, settings)
        notional = position.quantity * settings.contract.size * mark if position else 0.0
        margin = (
            position.quantity
            * settings.contract.size
            * position.entry_fill
            / settings.contract.leverage
            if position
            else 0.0
        )
        snapshots.append(
            {
                "time": time,
                "bar": i,
                "balance": round(balance, 8),
                "equity": round(equity, 8),
                "open_positions": 1 if position else 0,
                "exposure": round(notional / equity, 8) if equity > 0 else 0.0,
                "margin_usage": round(margin / equity, 8) if equity > 0 else 0.0,
            }
        )

        sl_distance = decision.sl_distance or 0.0
        tp_distance = decision.tp_distance or 0.0
        if i < last and decision.is_entry and sl_distance > 0 and tp_distance > 0:
            if position is None or position.side != decision.action:
                pending = PendingOrder(decision.action, sl_distance, tp_distance, i)

    return SimpleResult(trades, snapshots, rejections, signals)


__all__ = ["run_simple"]
