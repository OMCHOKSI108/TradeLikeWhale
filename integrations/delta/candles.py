"""Pure Delta candle-range parameter helpers."""

from __future__ import annotations

import time
from datetime import UTC, datetime

_SECONDS_PER_CANDLE = {
    "1m": 60,
    "3m": 180,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14400,
    "6h": 21600,
    "1d": 86400,
    "1w": 604800,
}


def candle_query(
    resolution: str,
    start: datetime | int | float | None = None,
    end: datetime | int | float | None = None,
) -> dict[str, int]:
    """Return Delta's UTC millisecond range for a candle request."""
    seconds = _SECONDS_PER_CANDLE[resolution]

    def epoch(value: datetime | int | float) -> int:
        if isinstance(value, datetime):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("Delta candle range must be timezone-aware")
            return int(value.astimezone(UTC).timestamp())
        return int(value)

    end_seconds = epoch(end) if end is not None else int(time.time())
    start_seconds = epoch(start) if start is not None else end_seconds - seconds * 2000
    if start_seconds >= end_seconds:
        raise ValueError("Delta candle start must be before end")
    return {"start": start_seconds * 1000, "end": end_seconds * 1000}
