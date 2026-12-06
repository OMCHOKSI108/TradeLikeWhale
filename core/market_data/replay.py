"""Historical replay is explicitly simulated data, never a live-price substitute."""

import csv
import os
from pathlib import Path

import pandas as pd


def load_candles(symbol, timeframe):
    if not symbol or any(
        char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#._+-" for char in symbol.upper()
    ):
        raise ValueError("Invalid symbol")
    from core.strategies.parameters import TIMEFRAMES

    if timeframe not in TIMEFRAMES:
        raise ValueError("Invalid timeframe")
    root = Path(os.getenv("DATA_DIR", "data")).resolve()
    candidates = [symbol, symbol.replace("#", "")]
    path = next(
        (
            root / f"{timeframe}_time" / f"{name}_{timeframe}.csv"
            for name in candidates
            if (root / f"{timeframe}_time" / f"{name}_{timeframe}.csv").is_file()
        ),
        None,
    )
    if path is None:
        raise ValueError(f"No replay data for {symbol}/{timeframe}")
    with path.open(newline="") as handle:
        rows = [row[-6:] for row in csv.reader(handle) if len(row) >= 6]
    frame = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
    frame["time"] = pd.to_datetime(frame["time"], errors="coerce", utc=True, format="mixed")
    for column in ["open", "high", "low", "close", "volume"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna().sort_values("time").drop_duplicates("time").reset_index(drop=True)
    if len(frame) < 320:
        raise ValueError("Replay needs at least 320 valid candles")
    return frame


class ReplayFeed:
    def __init__(self):
        self.frames = {}
        self.offsets = {}

    def next(self, symbol, timeframe):
        key = (symbol, timeframe)
        if key not in self.frames:
            self.frames[key] = load_candles(symbol, timeframe)
            self.offsets[key] = min(1000, len(self.frames[key]) - 1)
        frame = self.frames[key]
        offset = self.offsets[key]
        window = frame.iloc[max(0, offset - 999) : offset + 1].copy()
        self.offsets[key] = min(offset + 1, len(frame) - 1)
        price = float(window.iloc[-1].close)
        spread = (
            price * 0.0002
            if symbol.startswith(("BTC", "ETH"))
            else (0.01 if "JPY" in symbol else 0.0001)
        )
        return window, {
            "bid": price,
            "ask": price + spread,
            "server_time": int(window.iloc[-1].time.timestamp()),
        }
