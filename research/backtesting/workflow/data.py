"""Deterministic historical candle loading with strict validation."""

import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from research.backtesting.workflow.specs import data_candidates, timeframe_seconds

COLUMNS = ["ts", "open", "high", "low", "close", "volume"]


class DataUnavailable(ValueError):
    """Raised when a symbol/timeframe has no usable historical candles."""


@dataclass(frozen=True, slots=True)
class History:
    frame: pd.DataFrame
    symbol: str
    resolved_symbol: str
    timeframe: str
    path: str
    rows: int
    dropped_rows: int
    start: pd.Timestamp
    end: pd.Timestamp

    def meta(self) -> dict:
        return {
            "symbol": self.symbol,
            "resolved_symbol": self.resolved_symbol,
            "timeframe": self.timeframe,
            "path": self.path,
            "rows": self.rows,
            "dropped_rows": self.dropped_rows,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "seconds_per_bar": timeframe_seconds(self.timeframe),
        }


def _locate(symbol: str, timeframe: str, data_dir: Path) -> tuple[Path, str]:
    folder = data_dir / f"{timeframe}_time"
    for candidate in data_candidates(symbol):
        path = folder / f"{candidate}_{timeframe}.csv"
        if path.is_file():
            return path, candidate
    names = sorted(p.stem for p in folder.glob(f"*_{timeframe}.csv")) if folder.is_dir() else []
    raise DataUnavailable(
        f"No historical data for {symbol}/{timeframe}. Looked in {folder}. "
        f"Available: {names or 'none'}"
    )


def _timestamps(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_datetime(series, unit="s", errors="coerce", utc=True)
    return pd.to_datetime(series, errors="coerce", utc=True, format="mixed")


def _clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    frame = raw.copy()
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    if "time" in frame.columns and "ts" not in frame.columns:
        frame = frame.rename(columns={"time": "ts"})
    missing = [column for column in COLUMNS if column not in frame.columns]
    if missing:
        raise DataUnavailable(f"Missing required candle columns: {missing}")
    frame = frame[COLUMNS]
    frame["ts"] = _timestamps(frame["ts"])
    for column in COLUMNS[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    valid = frame.notna().all(axis=1)
    prices = frame[["open", "high", "low", "close"]]
    valid &= (prices > 0).all(axis=1)
    valid &= frame["volume"] >= 0
    valid &= frame["high"] >= prices.max(axis=1)
    valid &= frame["low"] <= prices.min(axis=1)
    dropped = int((~valid).sum())
    frame = frame[valid].sort_values("ts", kind="mergesort")
    frame = frame.drop_duplicates("ts", keep="first")
    return frame.reset_index(drop=True), dropped


def load_history(
    symbol: str,
    timeframe: str,
    *,
    data_dir: str | Path | None = None,
    start: str | None = None,
    end: str | None = None,
    minimum: int = 2,
) -> History:
    """Load, validate, sort, and slice candles; timestamps are UTC-aware."""
    timeframe_seconds(timeframe)
    root = Path(data_dir or os.getenv("DATA_DIR") or "data").resolve()
    path, resolved = _locate(symbol, timeframe, root)
    try:
        raw = pd.read_csv(path)
    except pd.errors.EmptyDataError as error:
        raise DataUnavailable(f"Empty historical file: {path}") from error
    if raw.empty:
        raise DataUnavailable(f"Empty historical file: {path}")
    frame, dropped = _clean(raw)
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] <= pd.Timestamp(end, tz="UTC")]
    frame = frame.reset_index(drop=True)
    if len(frame) < minimum:
        raise DataUnavailable(
            f"Only {len(frame)} valid candles for {symbol}/{timeframe}; need {minimum}"
        )
    return History(
        frame=frame,
        symbol=symbol.strip().upper(),
        resolved_symbol=resolved,
        timeframe=timeframe,
        path=str(path),
        rows=len(frame),
        dropped_rows=dropped,
        start=frame["ts"].iloc[0],
        end=frame["ts"].iloc[-1],
    )


def validate_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate an in-memory candle frame using the same rules as CSV loading."""
    cleaned, _ = _clean(frame)
    if cleaned.empty:
        raise DataUnavailable("No valid candles in supplied frame")
    return cleaned
