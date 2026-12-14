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

from backtester.simple.accounting import liquidation_triggered, snapshot
from backtester.simple.costs import CostProfile
from backtester.simple.decision import Decider
from backtester.simple.fills import fill_pending_order, mark_price
from backtester.simple.ledger import OpenPosition, close_position, completed_days, stamp
from backtester.simple.models import EngineSettings, PendingOrder, SimpleResult
from backtester.simple.stops import bar_atr, exit_hit, managed_stop
from backtester.simple.trades import SimpleTrade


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
    liquidated = False
    last = len(prepared) - 1

    for i in range(len(prepared)):
        row = prepared.iloc[i]
        time = stamp(row["ts"])
        open_, high, low, close = (float(row[key]) for key in ("open", "high", "low", "close"))
        decision = decider.at(prepared, i)
        signals[decision.action] = signals.get(decision.action, 0) + 1

        if pending is not None:
            if position is None:
                position, balance, reason = fill_pending_order(
                    pending,
                    ts=row["ts"],
                    open_=open_,
                    time=time,
                    bar=i,
                    balance=balance,
                    costs=costs,
                    settings=settings,
                )
                if reason is not None:
                    _reject(rejections, time, i, pending.side, reason)
            pending = None

        if position is not None:
            hit = exit_hit(position.side, position.sl, position.tp, open_, high, low)
            if hit is not None:
                reason = "TP" if hit[1] == "TARGET" else position.stop_reason
                trade, cash = close_position(
                    position,
                    raw_exit=hit[0],
                    time=time,
                    bar=i,
                    reason=reason,
                    costs=costs,
                    settings=settings,
                    trade_number=len(trades) + 1,
                )
                balance += cash
                if balance <= 0:
                    balance = 0.0
                    liquidated = True
                trades.append(trade)
                position = None

        if position is not None and i == last:
            trade, cash = close_position(
                position,
                raw_exit=close,
                time=time,
                bar=i,
                reason="END_OF_TEST",
                costs=costs,
                settings=settings,
                trade_number=len(trades) + 1,
            )
            balance += cash
            if balance <= 0:
                balance = 0.0
                liquidated = True
            trades.append(trade)
            position = None

        if position is not None:
            previous_sl = position.sl
            days = completed_days(position.funding_last, time)
            if days:
                position.funding += costs.funding(position.quantity, days)
                position.funding_last = time
            mark = mark_price(position.side, close, costs)
            position.sl, stop_reason = managed_stop(
                side=position.side,
                entry=position.entry_fill,
                current=position.sl,
                price=mark,
                atr=bar_atr(row, decision.atr),
                risk=position.risk,
                params=getattr(decider, "params", None),
                point=settings.contract.point,
            )
            if position.sl != previous_sl and stop_reason == "TSL":
                position.stop_reason = stop_reason
        else:
            mark = close

        if position is not None and liquidation_triggered(balance, position, mark, settings):
            trade, cash = close_position(
                position,
                raw_exit=close,
                time=time,
                bar=i,
                reason="LIQUIDATION",
                costs=costs,
                settings=settings,
                trade_number=len(trades) + 1,
            )
            balance = max(0.0, balance + cash)
            trades.append(trade)
            position = None
            liquidated = True

        snapshots.append(snapshot(balance, position, mark, time, i, settings))

        if liquidated:
            break

        sl_distance = decision.sl_distance or 0.0
        tp_distance = decision.tp_distance or 0.0
        if (
            i < last
            and position is None
            and decision.is_entry
            and sl_distance > 0
            and tp_distance > 0
        ):
            pending = PendingOrder(decision.action, sl_distance, tp_distance, i)

    return SimpleResult(trades, snapshots, rejections, signals, liquidated)


__all__ = ["run_simple"]
