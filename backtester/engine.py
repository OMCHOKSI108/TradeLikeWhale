"""Closed-bar backtest event loop: signal, delayed fill, stops, equity."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import pandas as pd

from backtester.config import BacktestConfig, resolve_parameters
from backtester.data import History, load_history
from backtester.execution import fill_order, memory_history, schedule_order
from backtester.signals import prepare_frame, signal_series, warmup_bars
from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.metrics import compute_metrics
from research.backtesting.workflow.models import Trade


@dataclass(slots=True)
class BacktestResult:
    config: BacktestConfig
    history: History
    parameters: dict[str, Any]
    trades: list[Trade]
    rejections: list[dict]
    snapshots: list[dict]
    metrics: dict[str, Any]
    drawdown: list[dict]
    daily_returns: list[dict]
    monthly_returns: list[dict]
    signals: dict[str, int]


def run(
    config: BacktestConfig,
    frame: pd.DataFrame | None = None,
    signal_fn=None,
    calendar: str | None = None,
) -> BacktestResult:
    """Run a historical simulation without importing or calling a broker."""
    history = (
        memory_history(frame, config)
        if frame is not None
        else load_history(
            config.symbol,
            config.timeframe,
            data_dir=config.data_dir,
            start=config.start,
            end=config.end,
        )
    )
    parameters = resolve_parameters(config)
    prepared = prepare_frame(history.frame, parameters, config.strategy)
    warmup = warmup_bars(parameters)
    if len(prepared) <= warmup + config.costs.delay_bars + 1:
        raise ValueError(
            f"Need more than {warmup + config.costs.delay_bars + 1} candles; got {len(prepared)}"
        )
    actions = (
        signal_fn(prepared) if signal_fn else signal_series(prepared, parameters, config.strategy)
    )
    if len(actions) != len(prepared):
        raise ValueError("Signal function must return one action per bar")
    sim = Simulator(config, config.spec())
    pending: dict[int, list[dict]] = {}
    last = len(prepared) - 1
    for bar, row in prepared.iterrows():
        candle = {
            "ts": pd.Timestamp(row["ts"]).isoformat(),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
        }
        for order in pending.pop(bar, []):
            fill_order(sim, config, order, candle, bar)
        sim.apply_bar(candle, bar)
        if bar == last:
            for position in list(sim.positions):
                sim.close_position(position, candle["close"], candle["ts"], bar, "END")
        sim.snapshot(candle, bar)
        if bar >= warmup and bar + config.costs.delay_bars <= last:
            action = actions[bar]
            atr = float(row["atr"])
            if action in {"BUY", "SELL"} and math.isfinite(atr) and atr > 0:
                schedule_order(
                    config,
                    pending,
                    bar + config.costs.delay_bars,
                    action,
                    atr,
                    bar,
                    f"{config.symbol}:{bar}:{action}",
                )
    calendar = calendar or ("crypto" if config.symbol.startswith(("BTC", "ETH")) else "fx")
    metrics, drawdown, daily, monthly = compute_metrics(
        sim.snapshots,
        sim.trades,
        config.initial_balance,
        config.timeframe,
        calendar=calendar,
        rejected_orders=len(sim.rejections),
    )
    counts = {
        "BUY": sum(1 for action in actions if action == "BUY"),
        "SELL": sum(1 for action in actions if action == "SELL"),
        "HOLD": sum(1 for action in actions if action == "HOLD"),
    }
    return BacktestResult(
        config=config,
        history=history,
        parameters=parameters,
        trades=sim.trades,
        rejections=sim.rejections,
        snapshots=sim.snapshots,
        metrics=metrics,
        drawdown=drawdown,
        daily_returns=daily,
        monthly_returns=monthly,
        signals=counts,
    )
