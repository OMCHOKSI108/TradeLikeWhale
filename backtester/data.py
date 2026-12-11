"""Deterministic historical candle loading with strict validation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from backtester.specs import data_candidates, timeframe_seconds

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
    derived_from: str | None = None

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
            "derived_from": self.derived_from,
        }


def _locate(symbol: str, timeframe: str, data_dir: Path) -> tuple[Path, str]:
    folder = data_dir / f"{timeframe}_time"
    for candidate in data_candidates(symbol):
        for extension in ("csv", "parquet"):
            path = folder / f"{candidate}_{timeframe}.{extension}"
            if path.is_file():
                return path, candidate
    names = (
        sorted(
            p.stem
            for extension in ("csv", "parquet")
            for p in folder.glob(f"*_{timeframe}.{extension}")
        )
        if folder.is_dir()
        else []
    )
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
    for alias in ("time", "time_utc"):
        if alias in frame.columns and "ts" not in frame.columns:
            frame = frame.rename(columns={alias: "ts"})
            break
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


def _derive_30min(frame: pd.DataFrame) -> pd.DataFrame:
    """Aggregate complete, adjacent 15-minute candles into 30-minute candles."""
    grouped = frame.set_index("ts").groupby(lambda stamp: stamp.floor("30min"))
    rows: list[dict[str, object]] = []
    for start, pair in grouped:
        timestamps = pair.index.to_list()
        if (
            len(timestamps) != 2
            or timestamps[0] != start
            or timestamps[1] - timestamps[0] != pd.Timedelta(minutes=15)
        ):
            continue
        rows.append(
            {
                "ts": start,
                "open": float(pair["open"].iloc[0]),
                "high": float(pair["high"].max()),
                "low": float(pair["low"].min()),
                "close": float(pair["close"].iloc[-1]),
                "volume": float(pair["volume"].sum()),
            }
        )
    return pd.DataFrame(rows, columns=COLUMNS)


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
    derived = False
    try:
        path, resolved = _locate(symbol, timeframe, root)
    except DataUnavailable:
        if timeframe != "30min":
            raise
        path, resolved = _locate(symbol, "15min", root)
        derived = True
    try:
        raw = pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)
    except pd.errors.EmptyDataError as error:
        raise DataUnavailable(f"Empty historical file: {path}") from error
    if raw.empty:
        raise DataUnavailable(f"Empty historical file: {path}")
    frame, dropped = _clean(raw)
    if derived:
        frame = _derive_30min(frame)
        if frame.empty:
            raise DataUnavailable(f"No complete 30-minute candles can be derived from {path}")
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
        derived_from="15min" if derived else None,
    )


def validate_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate an in-memory candle frame using the same rules as CSV loading."""
    cleaned, _ = _clean(frame)
    if cleaned.empty:
        raise DataUnavailable("No valid candles in supplied frame")
    return cleaned
