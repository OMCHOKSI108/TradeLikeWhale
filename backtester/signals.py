"""Closed-bar signal preparation shared by the canonical backtester."""

from __future__ import annotations

import math

import pandas as pd

from strategies.runtime import build_strategy
from strategies.TrendlineBreakTrendVol.python.signals import prepare as prepare_trendline
from strategies.TrendlineBreakTrendVol.python.strategy_v1 import params_from


def prepare_frame(
    frame: pd.DataFrame, parameters: dict, strategy_name: str | None = None
) -> pd.DataFrame:
    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Candles are missing columns: {sorted(missing)}")
    if strategy_name == "TrendlineBreakTrendVol":
        prepared = prepare_trendline(frame.copy(), params_from(parameters))
        prepared["atr"] = prepared["atr_sl"]
    else:
        runtime = build_strategy(strategy_name, parameters)
        prepared = runtime.prepare(frame).copy()
    prepared["ts"] = pd.to_datetime(prepared["ts"], utc=True)
    return prepared.sort_values("ts", kind="mergesort").reset_index(drop=True)


def warmup_bars(parameters: dict, strategy_name: str | None = None) -> int:
    if strategy_name == "Luxalgo":
        return max(2 * int(parameters.get("length", 14)), 1)
    periods = [
        int(parameters.get("ema_slow", 200)),
        int(parameters.get("macd_slow", 26)) + int(parameters.get("macd_sig", 9)),
        int(parameters.get("bb_period", 20)),
        int(parameters.get("rsi_period", 14)),
        int(parameters.get("atr_period", 14)),
        int(parameters.get("volume_period", 20)),
        20,
    ]
    return max(periods) + 10


def signal_series(
    prepared: pd.DataFrame, parameters: dict, strategy_name: str | None = None
) -> list[str]:
    """Return BUY/SELL/HOLD per bar using only that bar and prior history."""
    if strategy_name == "TrendlineBreakTrendVol":
        strategy = build_strategy(strategy_name, parameters)
        actions: list[str] = []
        for index in range(len(prepared)):
            if index + 1 >= len(prepared):
                actions.append("HOLD")
                continue
            if hasattr(strategy, "decide_prepared"):
                decision = strategy.decide_prepared(prepared, index)
            else:
                decision = strategy.decide(prepared.iloc[: index + 2])
            action = decision.get("action")
            actions.append(action if action in {"BUY", "SELL"} else "HOLD")
        return actions
    strategy = build_strategy(strategy_name, parameters)
    warmup = warmup_bars(parameters, strategy_name)
    if strategy_name == "Luxalgo":
        signals: list[str] = []
        for index, row in prepared.iterrows():
            if index < warmup:
                signals.append("HOLD")
                continue
            action, _ = strategy.signal(row)
            signals.append(action if action in {"BUY", "SELL"} else "HOLD")
        return signals
    ensemble_signals: list[str] = []
    for index, row in prepared.iterrows():
        atr = row.get("atr", 0.0)
        adx = row.get("adx", 0.0)
        if (
            index < warmup
            or not math.isfinite(float(atr))
            or float(atr) <= 0
            or not math.isfinite(float(adx))
        ):
            ensemble_signals.append("HOLD")
            continue
        action, _ = strategy.signal(row)
        ensemble_signals.append(action if action in {"BUY", "SELL"} else "HOLD")
    return ensemble_signals
