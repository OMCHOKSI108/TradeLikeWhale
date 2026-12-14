"""CSV discovery, tail inspection, progress rendering, and append helpers."""

from __future__ import annotations

import csv
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, TextIO

from backend.data_feeds.base import Candle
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
        parsed = datetime.fromisoformat(first.replace("Z", "+00:00"))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC)
    raise ValueError(f"No candles found in {path}")


def target_closed_candle(now: datetime, timeframe: str) -> datetime:
    seconds = TIMEFRAME_SECONDS[timeframe]
    epoch = int(now.astimezone(UTC).timestamp())
    return datetime.fromtimestamp((epoch // seconds) * seconds - seconds, UTC)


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
        for c in ordered:
            writer.writerow(
                [
                    c.time_utc.isoformat(),
                    float(c.open),
                    float(c.high),
                    float(c.low),
                    float(c.close),
                    float(c.volume),
                    float(c.spread),
                ]
            )
    return len(ordered)


def render_progress(
    label: str,
    current: datetime,
    start: datetime,
    end: datetime,
    added: int,
    *,
    status: str = "",
    done: bool = False,
    stream: TextIO | None = None,
) -> None:
    out = stream or sys.stdout
    total = (end - start).total_seconds()
    ratio = 1.0 if total <= 0 else max(0.0, min(1.0, (current - start).total_seconds() / total))
    filled = int(round(ratio * 24))
    bar = "#" * filled + "-" * (24 - filled)
    note = f" ({status})" if status else ""
    ending = "\n" if done else "\r"
    out.write(
        f"[{bar}] {ratio * 100:5.1f}% {label} +{added} bars -> {current.isoformat()}{note}{ending}"
    )
    out.flush()


def step_delta(timeframe: str, bars: int) -> timedelta:
    return timedelta(seconds=TIMEFRAME_SECONDS[timeframe] * bars)


__all__ = [
    "append_candles",
    "discover_csvs",
    "last_candle_time",
    "render_progress",
    "step_delta",
    "target_closed_candle",
]
