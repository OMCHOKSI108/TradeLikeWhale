"""Closed-bar backtest event loop: signal, delayed fill, stops, equity."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import pandas as pd

from backtester.config import BacktestConfig, resolve_parameters
from backtester.data import History, load_history, validate_frame
from backtester.signals import prepare_frame, signal_series, warmup_bars
from research.backtesting.workflow.account import Simulator
from research.backtesting.workflow.metrics import compute_metrics
from research.backtesting.workflow.models import Trade
from research.backtesting.workflow.sizing import fixed_volume, risk_volume, stop_distance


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


def _memory_history(frame: pd.DataFrame, config: BacktestConfig) -> History:
    clean = validate_frame(frame)
    return History(
        frame=clean,
        symbol=config.symbol.upper(),
        resolved_symbol=config.symbol.upper(),
        timeframe=config.timeframe,
        path="<in-memory>",
        rows=len(clean),
        dropped_rows=0,
        start=clean["ts"].iloc[0],
        end=clean["ts"].iloc[-1],
    )


def _schedule_order(
    config: BacktestConfig,
    pending: dict[int, list[dict]],
    due: int,
    side: str,
    atr: float,
    signal_bar: int,
    request_id: str,
) -> None:
    if any(item["request_id"] == request_id for items in pending.values() for item in items):
        return
    pending.setdefault(due, []).append(
        {"side": side, "atr": atr, "signal_bar": signal_bar, "request_id": request_id}
    )


def _fill_order(
    sim: Simulator, config: BacktestConfig, order: dict, candle: dict, bar: int
) -> None:
    side = order["side"]
    raw = candle["open"]
    opposite = [p for p in sim.positions if p.side != side]
    for position in list(opposite):
        sim.close_position(position, raw, candle["ts"], bar, "REVERSAL")
    if any(p.side == side for p in sim.positions):
        return
    atr = order["atr"]
    distance = stop_distance(atr, config.risk.sl_atr)
    equity = sim.equity(raw)
    spec = sim.spec
    if config.sizing.mode == "risk_percent":
        volume = risk_volume(
            equity,
            config.sizing.risk_percent / 100,
            distance,
            spec.contract_size,
            step=spec.lot_step,
            minimum=spec.lot_min,
            maximum=spec.lot_max,
        )
    else:
        volume = fixed_volume(
            config.sizing.lot,
            step=spec.lot_step,
            minimum=spec.lot_min,
            maximum=spec.lot_max,
        )
    entry = sim.fill_price(side, raw, entering=True)
    target_distance = stop_distance(atr, config.risk.tp_atr)
    direction = 1 if side == "BUY" else -1
    sl = entry - direction * distance
    tp = entry + direction * target_distance
    sim.open_position(
        request_id=order["request_id"],
        side=side,
        volume=volume,
        raw_price=raw,
        sl=sl,
        tp=tp,
        time=candle["ts"],
        bar=bar,
        equity=equity,
    )


def run(
    config: BacktestConfig,
    frame: pd.DataFrame | None = None,
    signal_fn=None,
    calendar: str | None = None,
) -> BacktestResult:
    """Run a historical simulation without importing or calling a broker."""
    history = (
        _memory_history(frame, config)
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
            _fill_order(sim, config, order, candle, bar)
        sim.apply_bar(candle, bar)
        if bar == last:
            for position in list(sim.positions):
                sim.close_position(position, candle["close"], candle["ts"], bar, "END")
        sim.snapshot(candle, bar)
        if bar >= warmup and bar + config.costs.delay_bars <= last:
            action = actions[bar]
            atr = float(row["atr"])
            if action in {"BUY", "SELL"} and math.isfinite(atr) and atr > 0:
                _schedule_order(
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
