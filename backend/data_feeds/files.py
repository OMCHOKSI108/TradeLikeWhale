import os
from pathlib import Path

from backend.core.strategies.parameters import TIMEFRAMES
from backend.data_feeds.replay import load_candles


def load_pair_data(pair, logger=None):
    frames = {}
    for timeframe in TIMEFRAMES:
        try:
            frames[timeframe] = load_candles(pair, timeframe).rename(columns={"time": "ts"})
        except ValueError as error:
            if logger:
                logger.warning("%s", error)
    return frames


def save_data(symbol, timeframe, df, logger=None):
    if timeframe not in TIMEFRAMES:
        raise ValueError("Invalid timeframe")
    if not symbol or any(
        char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#._+-" for char in symbol.upper()
    ):
        raise ValueError("Invalid symbol")
    folder = Path(os.getenv("DATA_DIR", "data")) / f"{timeframe}_time"
    folder.mkdir(parents=True, exist_ok=True)
    frame = df.rename(columns={"time": "ts"})[["ts", "open", "high", "low", "close", "volume"]]
    frame.to_csv(folder / f"{symbol}_{timeframe}.csv", index=False)
