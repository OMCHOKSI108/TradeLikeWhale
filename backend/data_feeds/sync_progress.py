"""Terminal progress-bar rendering for incremental CSV sync and historical backfill."""

from __future__ import annotations

import sys
from datetime import datetime
from typing import TextIO


def _emit(line: str, *, done: bool, stream: TextIO | None) -> None:
    out = stream or sys.stdout
    out.write(line + ("\n" if done else "\r"))
    out.flush()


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
    """Render forward-sync progress from ``start`` toward ``end``."""
    total = (end - start).total_seconds()
    ratio = 1.0 if total <= 0 else max(0.0, min(1.0, (current - start).total_seconds() / total))
    filled = int(round(ratio * 24))
    bar = "#" * filled + "-" * (24 - filled)
    note = f" ({status})" if status else ""
    _emit(
        f"[{bar}] {ratio * 100:5.1f}% {label} +{added} bars -> {current.isoformat()}{note}",
        done=done,
        stream=stream,
    )


def render_backfill_progress(
    label: str,
    earliest: datetime,
    added: int,
    *,
    done: bool = False,
    stream: TextIO | None = None,
) -> None:
    """Render progress while backfilling older candles before the existing CSV start."""
    bar = "#" * 24 if done else "<" * 6 + "-" * 18
    pct = "100.0%" if done else " scan "
    _emit(
        f"[{bar}] {pct} {label} backfill +{added} older bars -> {earliest.isoformat()}",
        done=done,
        stream=stream,
    )


__all__ = ["render_backfill_progress", "render_progress"]
