"""Canonical candle export for reproducible historical datasets."""

from __future__ import annotations

import csv
from pathlib import Path

from backend.data_feeds.base import Candle


def write_candles(path: str | Path, candles: list[Candle], *, overwrite: bool = False) -> Path:
    destination = Path(path)
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Dataset already exists: {destination}")
    ordered = sorted(candles, key=lambda candle: candle.time_utc)
    timestamps = [candle.time_utc for candle in ordered]
    if len(timestamps) != len(set(timestamps)):
        raise ValueError("Dataset contains duplicate candle timestamps")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    with temporary.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_utc", "open", "high", "low", "close", "volume", "spread"])
        for candle in ordered:
            writer.writerow(
                [
                    candle.time_utc.isoformat(),
                    float(candle.open),
                    float(candle.high),
                    float(candle.low),
                    float(candle.close),
                    float(candle.volume),
                    float(candle.spread),
                ]
            )
    temporary.replace(destination)
    return destination
