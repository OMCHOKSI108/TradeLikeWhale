"""Shared broker-payload normalization for independent data-feed adapters."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from backend.data_feeds.base import Candle


class BrokerDataFeed:
    def __init__(self, broker: Any) -> None:
        self.broker = broker

    def history(self, symbol: str, timeframe: str, start=None, end=None) -> list[Candle]:
        rows = self.broker.candles(symbol, timeframe).get("bars", [])
        candles = [self._candle(row) for row in rows]
        if start:
            candles = [candle for candle in candles if candle.time_utc >= start.astimezone(UTC)]
        if end:
            candles = [candle for candle in candles if candle.time_utc <= end.astimezone(UTC)]
        return candles

    def stream(self, symbol: str, timeframe: str) -> list[Candle]:
        return self.history(symbol, timeframe)

    @staticmethod
    def _candle(row: dict[str, Any]) -> Candle:
        value = row.get("time", row.get("ts"))
        if isinstance(value, (int, float)):
            timestamp = datetime.fromtimestamp(value, UTC)
        elif isinstance(value, datetime):
            timestamp = value
        else:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return Candle(
            time_utc=timestamp,
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=float(row.get("volume", row.get("tick_volume", 0))),
            spread=float(row.get("spread", 0)),
        )
