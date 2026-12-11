"""Broker-neutral candle and feed contracts."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Candle:
    time_utc: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    spread: float = 0.0

    def __post_init__(self) -> None:
        if self.time_utc.tzinfo is None or self.time_utc.utcoffset() is None:
            raise ValueError("Candle time must be timezone-aware UTC")
        object.__setattr__(self, "time_utc", self.time_utc.astimezone(UTC))
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(value) and value > 0 for value in prices):
            raise ValueError("Candle prices must be positive and finite")
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("Candle high/low range is inconsistent")
        if not math.isfinite(self.volume) or self.volume < 0:
            raise ValueError("Candle volume must be finite and non-negative")
        if not math.isfinite(self.spread) or self.spread < 0:
            raise ValueError("Candle spread must be finite and non-negative")


class DataFeed(Protocol):
    def history(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[Candle]: ...

    def stream(self, symbol: str, timeframe: str) -> list[Candle]: ...
