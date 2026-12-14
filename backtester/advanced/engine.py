"""Monthly-reset execution for the isolated LuxAlgo Advanced run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from backtester.advanced.models import LuxAlgoAdvancedConfig
from backtester.advanced.monthly import settle_month
from backtester.simple.accounting import liquidation_triggered, snapshot
from backtester.simple.costs import CostProfile
from backtester.simple.fills import mark_price, open_position, volume_for
from backtester.simple.ledger import OpenPosition, close_position, stamp, usd_factor
from backtester.simple.models import Contract, EngineSettings
from backtester.simple.stops import exit_hit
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


def _settings(
    config: LuxAlgoAdvancedConfig,
    symbol: str,
    timeframe: str,
    contract: Contract,
) -> EngineSettings:
    return EngineSettings(
        symbol=symbol,
        timeframe=timeframe,
        strategy_id=config.strategy_id,
        regime="delta",
        initial_balance=config.monthly_reset_balance,
        sizing_mode="risk_percent",
        lot=contract.lot_min,
        risk_percent=config.risk_percent,
        max_loss_per_trade=config.max_loss_per_trade,
        contract=contract,
        min_history=0,
        maintenance_margin_rate=contract.maintenance_margin_rate,
    )


def _close(
    position: OpenPosition,
    *,
    raw_exit: float,
    time: str,
    bar: int,
    reason: str,
    costs: CostProfile,
    settings: EngineSettings,
    number: int,
) -> tuple[SimpleTrade, float]:
    return close_position(
        position,
        raw_exit=raw_exit,
        time=time,
        bar=bar,
        reason=reason,
        costs=costs,
        settings=settings,
        trade_number=number,
    )


def simulate_month(
    prepared: pd.DataFrame,
    indices: list[int],
    *,
    month: str,
    config: LuxAlgoAdvancedConfig,
    contract: Contract,
    costs: CostProfile,
    trade_number_start: int,
) -> tuple[AdvancedMonth, list[SimpleTrade], int]:
    settings = _settings(
        config, str(prepared.attrs["symbol"]), str(prepared.attrs["timeframe"]), contract
    )
    balance = config.monthly_reset_balance
    position: OpenPosition | None = None
    pending: tuple[str, float, float, int] | None = None
    trades: list[SimpleTrade] = []
    snapshots: list[dict[str, Any]] = []
    rejected = 0
    number = trade_number_start
    last = indices[-1]

    for i in indices:
        row = prepared.iloc[i]
        time = stamp(row["ts"])
        open_, high, low, close = (float(row[key]) for key in ("open", "high", "low", "close"))

        if pending is not None and pending[3] + 1 == i and position is None:
            side, sl_distance, tp_distance, _ = pending
            fill = costs.fill_price(side, open_, entering=True)
            volume = volume_for(
                settings,
                balance,
                sl_distance,
                costs,
                entry_price=fill,
                side=side,
            )
            margin = (
                volume * contract.size * fill / contract.leverage * usd_factor(contract, fill)
                if volume > 0
                else 0.0
            )
            if volume <= 0:
                rejected += 1
            elif margin > balance:
                rejected += 1
            else:
                position = open_position(
                    side=side,
                    raw_price=open_,
                    fill=fill,
                    volume=volume,
                    time=time,
                    bar=i,
                    sl_distance=sl_distance,
                    tp_distance=tp_distance,
                    costs=costs,
                    settings=settings,
                )
                balance -= position.entry_commission + position.entry_gst
            pending = None

        if position is not None:
            hit = exit_hit(position.side, position.sl, position.tp, open_, high, low)
            if hit is not None:
                reason = "TP" if hit[1] == "TARGET" else "SL"
                trade, cash = _close(
                    position,
                    raw_exit=hit[0],
                    time=time,
                    bar=i,
                    reason=reason,
                    costs=costs,
                    settings=settings,
                    number=number,
                )
                number += 1
                balance = max(0.0, balance + cash)
                trades.append(trade)
                position = None

        if position is not None and i == last:
            trade, cash = _close(
                position,
                raw_exit=close,
                time=time,
                bar=i,
                reason="END_OF_MONTH",
                costs=costs,
                settings=settings,
                number=number,
            )
            number += 1
            balance = max(0.0, balance + cash)
            trades.append(trade)
            position = None

        mark = mark_price(position.side, close, costs) if position else close
        if position is not None and liquidation_triggered(balance, position, mark, settings):
            trade, cash = _close(
                position,
                raw_exit=close,
                time=time,
                bar=i,
                reason="LIQUIDATION",
                costs=costs,
                settings=settings,
                number=number,
            )
            number += 1
            balance = max(0.0, balance + cash)
            trades.append(trade)
            position = None

        snapshots.append(snapshot(balance, position, mark, time, i, settings))

        if position is None and i < last:
            atr = float(row.get("luxalgo_atr", 0.0) or 0.0)
            if pd.notna(atr) and atr > 0:
                if bool(row.get("signal_buy", False)):
                    pending = (
                        "BUY",
                        config.stop_atr_mult * atr,
                        config.risk_reward * config.stop_atr_mult * atr,
                        i,
                    )
                elif bool(row.get("signal_sell", False)):
                    pending = (
                        "SELL",
                        config.stop_atr_mult * atr,
                        config.risk_reward * config.stop_atr_mult * atr,
                        i,
                    )

    settled = settle_month(ending_balance=balance, reset_balance=config.monthly_reset_balance)
    winning = sum(trade.net_pnl > 0 for trade in trades)
    losing = sum(trade.net_pnl < 0 for trade in trades)
    result = AdvancedMonth(
        month=month,
        ending_balance=balance,
        profit_loss=settled["profit_loss"],
        withdrawal=settled["withdrawal"],
        deposit=settled["deposit"],
        trades=len(trades),
        winning_trades=winning,
        losing_trades=losing,
        costs=sum(trade.costs for trade in trades),
        points=sum(trade.points for trade in trades),
        rejected_orders=rejected,
        snapshots=snapshots,
    )
    return result, trades, number


__all__ = ["AdvancedMonth", "simulate_month"]
