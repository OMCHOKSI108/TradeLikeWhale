"""CSV discovery, tail inspection, progress rendering, and append helpers."""

from __future__ import annotations

import csv
import io
import os
import shutil
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from backend.data_feeds.base import Candle
from backend.data_feeds.sync_progress import render_backfill_progress, render_progress
from backend.data_feeds.sync_sources import TIMEFRAME_SECONDS


def discover_csvs(
    source: Literal["delta", "mt5"],
    data_dir: str | Path = "data",
    *,
    symbol: str | None = None,
    timeframe: str | None = None,
) -> list[tuple[str, str, Path]]:
    root = Path(data_dir) / source
    if not root.is_dir():
        return []
    candidates: list[Path] = []
    if source == "delta":
        candidates.extend(sorted(root.glob("*/*.csv")))
    else:
        candidates.extend(
            p for p in sorted(root.glob("*/*.csv")) if p.parent.name != "history_2016_2026"
        )
        candidates.extend(sorted((root / "history_2016_2026").glob("*/*.csv")))
    wanted_sym = symbol.strip().upper() if symbol else None
    wanted_tf = timeframe.strip() if timeframe else None
    found: list[tuple[str, str, Path]] = []
    for path in candidates:
        sym, tf = path.parent.name, path.stem
        if tf not in TIMEFRAME_SECONDS:
            continue
        if wanted_sym and sym.upper() != wanted_sym:
            continue
        if wanted_tf and tf != wanted_tf:
            continue
        found.append((sym, tf, path))
    return sorted(found, key=lambda item: (item[0], item[1], str(item[2])))


def _parse_row_timestamp(raw: str) -> datetime:
    first = raw.split(",", 1)[0].strip()
    parsed = datetime.fromisoformat(first.replace("Z", "+00:00"))
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC)


def first_candle_time(path: Path) -> datetime:
    """Return the UTC timestamp of the earliest candle row in a CSV."""
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped or stripped.startswith("time_utc"):
                continue
            return _parse_row_timestamp(stripped)
    raise ValueError(f"No candles found in {path}")


def last_candle_time(path: Path) -> datetime:
    with path.open("rb") as handle:
        handle.seek(0, 2)
        size = handle.tell()
        handle.seek(max(0, size - 4096))
        lines = [
            line.strip() for line in handle.read().decode("utf-8").splitlines() if line.strip()
        ]
    for line in reversed(lines):
        first = line.split(",", 1)[0]
        if first == "time_utc":
            continue
        return _parse_row_timestamp(line)
    raise ValueError(f"No candles found in {path}")


def target_closed_candle(now: datetime, timeframe: str) -> datetime:
    seconds = TIMEFRAME_SECONDS[timeframe]
    epoch = int(now.astimezone(UTC).timestamp())
    return datetime.fromtimestamp((epoch // seconds) * seconds - seconds, UTC)


def _candle_row(candle: Candle) -> list[object]:
    return [
        candle.time_utc.isoformat(),
        float(candle.open),
        float(candle.high),
        float(candle.low),
        float(candle.close),
        float(candle.volume),
        float(candle.spread),
    ]


def prepend_candles(path: Path, candles: list[Candle], *, before: datetime) -> int:
    """Atomically prepend unique closed candles strictly earlier than ``before``."""
    unique = {c.time_utc: c for c in candles if c.time_utc < before}
    if not unique:
        return 0
    ordered = [unique[ts] for ts in sorted(unique)]
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as dst_bin:
            wrapper = io.TextIOWrapper(dst_bin, encoding="utf-8", newline="")
            writer = csv.writer(wrapper)
            writer.writerow(["time_utc", "open", "high", "low", "close", "volume", "spread"])
            for candle in ordered:
                writer.writerow(_candle_row(candle))
            wrapper.flush()
            wrapper.detach()
            with path.open("rb") as src_bin:
                first_line = src_bin.readline()
                if not first_line.lstrip().startswith(b"time_utc"):
                    dst_bin.write(first_line)
                shutil.copyfileobj(src_bin, dst_bin)
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return len(ordered)


def append_candles(path: Path, candles: list[Candle], *, after: datetime, up_to: datetime) -> int:
    unique = {c.time_utc: c for c in candles if after < c.time_utc <= up_to}
    if not unique:
        return 0
    needs_newline = False
    with path.open("rb") as handle:
        handle.seek(0, 2)
        if handle.tell() > 0:
            handle.seek(-1, 2)
            needs_newline = handle.read(1) != b"\n"
    ordered = [unique[ts] for ts in sorted(unique)]
    with path.open("a", newline="") as handle:
        if needs_newline:
            handle.write("\n")
        writer = csv.writer(handle)
        for candle in ordered:
            writer.writerow(_candle_row(candle))
    return len(ordered)


def step_delta(timeframe: str, bars: int) -> timedelta:
    return timedelta(seconds=TIMEFRAME_SECONDS[timeframe] * bars)


__all__ = [
    "append_candles",
    "discover_csvs",
    "first_candle_time",
    "last_candle_time",
    "prepend_candles",
    "render_backfill_progress",
    "render_progress",
    "step_delta",
    "target_closed_candle",
]
