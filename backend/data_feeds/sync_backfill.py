"""Backward historical backfill before the earliest candle in an existing CSV."""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal, TextIO

from backend.data_feeds.base import Candle
from backend.data_feeds.sync_csv import first_candle_time, prepend_candles, step_delta
from backend.data_feeds.sync_progress import render_backfill_progress
from backend.data_feeds.sync_sources import CandleFetcher

CHUNK_BARS = {"delta": 3600, "mt5": 1000}
MAX_MT5_CHUNK = timedelta(days=180)
WEEKEND_PROBE = timedelta(days=7)


def chunk_step_for(source: Literal["delta", "mt5"], timeframe: str) -> timedelta:
    """Return bounded fetch chunk duration per source/timeframe."""
    step = step_delta(timeframe, CHUNK_BARS[source])
    return min(step, MAX_MT5_CHUNK) if source == "mt5" else step


def backfill_csv(
    source: Literal["delta", "mt5"],
    symbol: str,
    timeframe: str,
    path: Path,
    *,
    fetcher: CandleFetcher,
    delay: float,
    stream: TextIO | None,
) -> tuple[datetime, datetime, int]:
    """Fetch and prepend any historical candles older than the earliest CSV row."""
    initial_first = first_candle_time(path)
    earliest = initial_first
    chunk_step = chunk_step_for(source, timeframe)
    label = f"{symbol} {timeframe}"
    collected: dict[datetime, Candle] = {}
    written = 0
    try:
        while True:
            chunk_end = earliest - timedelta(seconds=1)
            chunk_start = earliest - chunk_step
            candles = fetcher.fetch(symbol, timeframe, chunk_start, chunk_end)
            older = [c for c in candles if c.time_utc < earliest]
            if not older and (chunk_end - chunk_start) < timedelta(days=5):
                candles = fetcher.fetch(symbol, timeframe, earliest - WEEKEND_PROBE, chunk_end)
                older = [c for c in candles if c.time_utc < earliest]
            if not older:
                break
            for candle in older:
                collected[candle.time_utc] = candle
            earliest = min(c.time_utc for c in older)
            render_backfill_progress(label, earliest, len(collected), done=False, stream=stream)
            if delay > 0:
                time.sleep(delay)
    finally:
        if collected:
            written = prepend_candles(path, list(collected.values()), before=initial_first)
    if written:
        render_backfill_progress(label, earliest, written, done=True, stream=stream)
    return initial_first, earliest, written


__all__ = ["CHUNK_BARS", "backfill_csv", "chunk_step_for"]
