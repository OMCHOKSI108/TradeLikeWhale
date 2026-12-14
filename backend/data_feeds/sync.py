"""Incremental CSV synchronization for Delta Exchange and MT5 datasets."""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TextIO

from backend.data_feeds.sync_backfill import CHUNK_BARS, backfill_csv, chunk_step_for
from backend.data_feeds.sync_csv import (
    append_candles,
    discover_csvs,
    first_candle_time,
    last_candle_time,
    prepend_candles,
    render_backfill_progress,
    render_progress,
    step_delta,
    target_closed_candle,
)
from backend.data_feeds.sync_sources import CandleFetcher, build_fetcher


@dataclass(frozen=True, slots=True)
class SyncResult:
    source: str
    symbol: str
    timeframe: str
    path: Path
    previous_last: datetime
    last_gathered: datetime
    added: int
    previous_first: datetime | None = None
    earliest_gathered: datetime | None = None
    backfilled: int = 0


def sync_csv(
    source: Literal["delta", "mt5"],
    symbol: str,
    timeframe: str,
    path: Path,
    *,
    fetcher: CandleFetcher,
    now: datetime | None = None,
    delay: float = 0.05,
    backfill: bool = True,
    stream: TextIO | None = None,
) -> SyncResult:
    """Backfill older history (when available) and append closed candles up to ``now``."""
    if backfill:
        previous_first, earliest_gathered, backfilled = backfill_csv(
            source, symbol, timeframe, path, fetcher=fetcher, delay=delay, stream=stream
        )
    else:
        previous_first = earliest_gathered = first_candle_time(path)
        backfilled = 0
    runtime = (now or datetime.now(UTC)).astimezone(UTC)
    target = target_closed_candle(runtime, timeframe)
    previous = last_candle_time(path)
    label = f"{symbol} {timeframe}"
    if previous >= target:
        render_progress(
            label, previous, previous, target, 0, status="up-to-date", done=True, stream=stream
        )
        return SyncResult(
            source, symbol, timeframe, path, previous, previous, 0,
            previous_first, earliest_gathered, backfilled,
        )
    bar_step = step_delta(timeframe, 1)
    chunk_step = chunk_step_for(source, timeframe)
    cursor = previous + bar_step
    last_gathered, total_added = previous, 0
    while cursor <= target and last_gathered < target:
        chunk_end = min(cursor + chunk_step, target + bar_step)
        candles = fetcher.fetch(symbol, timeframe, cursor, chunk_end)
        total_added += append_candles(path, candles, after=last_gathered, up_to=target)
        newer = [c.time_utc for c in candles if last_gathered < c.time_utc <= target]
        last_gathered = max(newer) if newer else min(chunk_end - bar_step, target)
        cursor = max(chunk_end, last_gathered + bar_step)
        done = last_gathered >= target or cursor > target
        render_progress(
            label, last_gathered, previous, target, total_added, done=done, stream=stream
        )
        if not done and delay > 0:
            time.sleep(delay)
    return SyncResult(
        source, symbol, timeframe, path, previous, last_gathered, total_added,
        previous_first, earliest_gathered, backfilled,
    )


def sync_all(
    source: Literal["delta", "mt5"],
    *,
    data_dir: str | Path = "data",
    symbol: str | None = None,
    timeframe: str | None = None,
    fetcher: CandleFetcher | None = None,
    gateway_url: str | None = None,
    now: datetime | None = None,
    delay: float = 0.05,
    backfill: bool = True,
    stream: TextIO | None = None,
) -> list[SyncResult]:
    targets = discover_csvs(source, data_dir, symbol=symbol, timeframe=timeframe)
    if not targets:
        raise FileNotFoundError(f"No {source} CSV files found under {Path(data_dir) / source}")
    active = fetcher or build_fetcher(source, gateway_url=gateway_url)
    return [
        sync_csv(
            source,
            sym,
            tf,
            path,
            fetcher=active,
            now=now,
            delay=delay,
            backfill=backfill,
            stream=stream,
        )
        for sym, tf, path in targets
    ]


def sync_cli(source: Literal["delta", "mt5"], argv: list[str] | None = None) -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(description=f"Append latest {source.upper()} candles")
    parser.add_argument("--symbol", help="Filter to one symbol, e.g. XAUTUSD or XAUUSD")
    parser.add_argument("--timeframe", "--tf", dest="timeframe", help="Filter to one timeframe")
    parser.add_argument("--data-dir", default="data", help="Root data directory (default: data)")
    parser.add_argument("--delay", type=float, default=0.05, help="Pause between chunks (seconds)")
    parser.add_argument(
        "--no-backfill",
        action="store_true",
        help="Skip probing for earlier candles before the existing CSV start",
    )
    if source == "mt5":
        parser.add_argument("--gateway-url", help="Override MT5_GATEWAY_URL")
    args = parser.parse_args(argv)
    try:
        results = sync_all(
            source,
            data_dir=args.data_dir,
            symbol=args.symbol,
            timeframe=args.timeframe,
            gateway_url=getattr(args, "gateway_url", None),
            delay=args.delay,
            backfill=not args.no_backfill,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    added = sum(r.added for r in results)
    backfilled = sum(r.backfilled for r in results)
    if backfilled:
        print(
            f"Synced {len(results)} {source.upper()} file(s); "
            f"backfilled {backfilled} earlier candle(s), appended {added} candle(s)."
        )
    else:
        print(f"Synced {len(results)} {source.upper()} file(s); appended {added} candle(s).")
    return 0


__all__ = [
    "CHUNK_BARS",
    "SyncResult",
    "append_candles",
    "backfill_csv",
    "discover_csvs",
    "first_candle_time",
    "last_candle_time",
    "prepend_candles",
    "render_backfill_progress",
    "render_progress",
    "sync_all",
    "sync_cli",
    "sync_csv",
    "target_closed_candle",
]
