"""Bid/ask M15 history loader for the trendline backtest."""

from pathlib import Path

import pandas as pd

BID = ["open", "high", "low", "close"]
ASK = ["ask_open", "ask_high", "ask_low", "ask_close"]


def resolve_path(symbol: str, timeframe: str, data_dir: str | None = None) -> Path:
    root = Path(data_dir) if data_dir else Path("data")
    folder = root / f"{timeframe}_time"
    stem = symbol.rstrip("#")
    for candidate in (symbol, stem, f"{stem}#"):
        path = folder / f"{candidate}_{timeframe}.csv"
        if path.exists():
            return path
    available = sorted(p.name for p in folder.glob("*.csv")) if folder.exists() else []
    raise FileNotFoundError(
        f"No {timeframe} data for {symbol} under {folder}. Available: {available}"
    )


def load_frame(
    symbol: str,
    timeframe: str = "15min",
    *,
    start: str | None = None,
    end: str | None = None,
    data_dir: str | None = None,
) -> tuple[pd.DataFrame, Path]:
    path = resolve_path(symbol, timeframe, data_dir)
    frame = pd.read_csv(path)
    frame.columns = [c.strip().lower() for c in frame.columns]
    time_col = next((c for c in ("ts", "timestamp", "gmt time", "time") if c in frame), None)
    if time_col is None:
        raise ValueError(f"{path} has no timestamp column")
    missing = [c for c in BID + ASK if c not in frame.columns]
    if missing:
        raise ValueError(f"{path} is missing bid/ask columns: {missing}")
    frame["ts"] = pd.to_datetime(frame[time_col], utc=True, format="mixed")
    frame = frame.dropna(subset=["ts"]).sort_values("ts")
    frame = frame.drop_duplicates("ts", keep="last").reset_index(drop=True)
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] < pd.Timestamp(end, tz="UTC")]
    numeric = BID + ASK
    frame[numeric] = frame[numeric].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=numeric).reset_index(drop=True)
    if frame.empty:
        raise ValueError(f"No rows left for {symbol} after validation/filtering")
    for col in ("open", "high", "low", "close"):
        frame[col] = frame[col].astype(float)
    return frame, path
