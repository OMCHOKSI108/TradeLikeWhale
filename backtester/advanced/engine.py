"""Monthly-reset simulation loop shared across all registered strategies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from backtester.advanced.execution import close_trade, fill_pending, step_open_position
from backtester.advanced.monthly import settle_month
from backtester.simple.accounting import equity, liquidation_triggered, snapshot
from backtester.simple.costs import CostProfile
from backtester.simple.decision import Decider
from backtester.simple.ledger import stamp
from backtester.simple.models import EngineSettings, PendingOrder, entry_blocked_by_weekday
from backtester.simple.stops import bar_atr
from backtester.simple.trades import SimpleTrade


@dataclass(slots=True)
class AdvancedMonth:
    month: str
    ending_balance: float
    profit_loss: float
    withdrawal: float
    deposit: float
    trades: int
    winning_trades: int
    losing_trades: int
    costs: float
    points: float
    rejected_orders: int
    snapshots: list[dict[str, Any]]


def simulate_month(
    prepared: pd.DataFrame,
    indices: list[int],
    *,
    decider: Decider,
    month: str,
    settings: EngineSettings,
    costs: CostProfile,
    trade_number_start: int,
) -> tuple[AdvancedMonth, list[SimpleTrade], int]:
    balance = float(settings.initial_balance)
    peak_equity, position, pending = balance, None, None
    trades: list[SimpleTrade] = []
    snapshots: list[dict[str, Any]] = []
    rejected, number, last = 0, trade_number_start, indices[-1]
    params = getattr(decider, "params", None)

    for i in indices:
        row = prepared.iloc[i]
        time = stamp(row["ts"])
        open_, high, low, close = (float(row[key]) for key in ("open", "high", "low", "close"))
        decision = decider.at(prepared, i)
        if pending is not None and position is None:
            if not entry_blocked_by_weekday(row["ts"], settings.no_trade_weekdays):
                position, balance, was_rejected = fill_pending(
                    pending,
                    open_=open_,
                    time=time,
                    bar=i,
                    balance=balance,
                    costs=costs,
                    settings=settings,
                )
                rejected += int(was_rejected)
            pending = None
        if position is not None:
            position, balance, mark, number = step_open_position(
                position,
                open_=open_,
                high=high,
                low=low,
                close=close,
                time=time,
                bar=i,
                last=last,
                atr=bar_atr(row, decision.atr),
                params=params,
                balance=balance,
                costs=costs,
                settings=settings,
                number=number,
                trades=trades,
            )
            if position is not None and liquidation_triggered(balance, position, mark, settings):
                trade, balance, number = close_trade(
                    position,
                    raw_exit=close,
                    time=time,
                    bar=i,
                    reason="LIQUIDATION",
                    balance=balance,
                    costs=costs,
                    settings=settings,
                    number=number,
                )
                trades.append(trade)
                position = None
        else:
            mark = close
        current_equity = equity(balance, position, mark, settings)
        peak_equity = max(peak_equity, current_equity)
        drawdown = (peak_equity - current_equity) / peak_equity if peak_equity > 0 else 0.0
        snap = snapshot(balance, position, mark, time, i, settings)
        snap["drawdown"] = round(drawdown, 8)
        snapshots.append(snap)
        if (
            position is None
            and i < last
            and decision.is_entry
            and decision.sl_distance is not None
            and decision.tp_distance is not None
        ):
            pending = PendingOrder(decision.action, decision.sl_distance, decision.tp_distance, i)

    settled = settle_month(ending_balance=balance, reset_balance=settings.initial_balance)
    result = AdvancedMonth(
        month=month,
        ending_balance=balance,
        profit_loss=settled["profit_loss"],
        withdrawal=settled["withdrawal"],
        deposit=settled["deposit"],
        trades=len(trades),
        winning_trades=sum(t.net_pnl > 0 for t in trades),
        losing_trades=sum(t.net_pnl < 0 for t in trades),
        costs=sum(t.costs for t in trades),
        points=sum(t.points for t in trades),
        rejected_orders=rejected,
        snapshots=snapshots,
    )
    return result, trades, number


__all__ = ["AdvancedMonth", "simulate_month"]
