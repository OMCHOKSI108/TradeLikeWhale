"""Explicit clean-series selection for the simple backtester.

The legacy ``*_time`` resolver prefers ``XAUUSD#``/``BTCUSD#`` aliases, which
are stale in this repository.  The simple path therefore searches the clean
MT5 download first, then Delta, then the canonical files, and records exactly
which file it used.  Nothing is derived silently.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from backtester.data import DataUnavailable, validate_frame
from backtester.specs import canonical_symbol, timeframe_seconds


@dataclass(frozen=True, slots=True)
class Series:
    frame: pd.DataFrame
    symbol: str
    timeframe: str
    path: str
    source: str
    rows: int
    file_rows: int
    dropped_rows: int
    start: str
    end: str
    sha256: str

    def meta(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "path": self.path,
            "source": self.source,
            "rows": self.rows,
            "file_rows": self.file_rows,
            "dropped_rows": self.dropped_rows,
            "start": self.start,
            "end": self.end,
            "sha256": self.sha256,
        }


def _candidates(
    canonical: str, timeframe: str, root: Path, broker: str | None = None
) -> list[tuple[Path, str]]:
    mt5 = [
        (
            root / "mt5" / "history_2016_2026" / canonical / f"{timeframe}.csv",
            "mt5_history_2016_2026",
        ),
        (root / "mt5" / canonical / f"{timeframe}.csv", "mt5"),
    ]
    delta = [(root / "delta" / canonical / f"{timeframe}.csv", "delta")]
    canonical_time = [
        (root / f"{timeframe}_time" / f"{canonical}_{timeframe}.csv", "canonical_time"),
        (root / f"{timeframe}_time" / f"{canonical}#_{timeframe}.csv", "canonical_time"),
    ]
    if broker == "delta":
        return [*delta, *mt5, *canonical_time]
    return [*mt5, *delta, *canonical_time]


def load_series(
    symbol: str,
    timeframe: str,
    *,
    data_dir: str | Path = "data",
    start: str | None = None,
    end: str | None = None,
    minimum: int = 210,
    path: str | Path | None = None,
    source: str = "csv",
    broker: str | None = None,
) -> Series:
    """Load one validated series and expose its provenance.

    ``path`` selects an explicit CSV, which is how a per-strategy runner takes
    the caller's own file.  Without it the clean in-repo candidates are used.
    """
    timeframe_seconds(timeframe)
    canonical = canonical_symbol(symbol)
    root = Path(data_dir)
    chosen: tuple[Path, str] | None = None
    if path is not None:
        explicit = Path(path)
        if not explicit.is_file():
            raise DataUnavailable(f"CSV not found: {explicit}")
        chosen = (explicit, source)
    else:
        for candidate, label in _candidates(canonical, timeframe, root, broker):
            if candidate.is_file():
                chosen = (candidate, label)
                break
    if chosen is None:
        tried = [str(candidate) for candidate, _ in _candidates(canonical, timeframe, root, broker)]
        raise DataUnavailable(f"No historical data for {canonical}/{timeframe}. Looked in: {tried}")
    path, source = chosen
    raw = pd.read_csv(path)
    if raw.empty:
        raise DataUnavailable(f"Empty historical file: {path}")
    frame = validate_frame(raw)
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] <= pd.Timestamp(end, tz="UTC")]
    frame = frame.reset_index(drop=True)
    if len(frame) < minimum:
        raise DataUnavailable(
            f"Only {len(frame)} valid candles for {canonical}/{timeframe}; need {minimum}"
        )
    return Series(
        frame=frame,
        symbol=canonical,
        timeframe=timeframe,
        path=str(path.resolve()),
        source=source,
        rows=len(frame),
        file_rows=len(raw),
        dropped_rows=len(raw) - len(frame),
        start=frame["ts"].iloc[0].isoformat(),
        end=frame["ts"].iloc[-1].isoformat(),
        sha256="sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(),
    )


__all__ = ["Series", "load_series"]
