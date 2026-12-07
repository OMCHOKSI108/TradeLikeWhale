"""Closed-bar signal generation for the same ensemble used by the trading worker."""

import math

import pandas as pd

from core.strategies.ensemble.implementation import EnsembleStrategy


def prepare_frame(frame: pd.DataFrame, parameters: dict) -> pd.DataFrame:
    """Add the exact indicators the worker evaluates; all are backward-looking."""
    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Candles are missing columns: {sorted(missing)}")
    prepared = EnsembleStrategy(config=parameters).prepare_data(frame)
    prepared = prepared.copy()
    prepared["ts"] = pd.to_datetime(prepared["ts"], utc=True)
    return prepared.sort_values("ts", kind="mergesort").reset_index(drop=True)


def warmup_bars(parameters: dict) -> int:
    """Conservatively skip unstable indicator windows before trading."""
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


def signal_series(prepared: pd.DataFrame, parameters: dict) -> list[str]:
    """Return BUY/SELL/HOLD per bar, using only that bar and earlier history."""
    strategy = EnsembleStrategy(config=parameters)
    warmup = warmup_bars(parameters)
    signals: list[str] = []
    for index, row in prepared.iterrows():
        atr = row.get("atr", 0.0)
        adx = row.get("adx", 0.0)
        if (
            index < warmup
            or not math.isfinite(float(atr))
            or float(atr) <= 0
            or not math.isfinite(float(adx))
        ):
            signals.append("HOLD")
            continue
        action, _ = strategy.generate_signal(row)
        signals.append(action if action in {"BUY", "SELL"} else "HOLD")
    return signals
