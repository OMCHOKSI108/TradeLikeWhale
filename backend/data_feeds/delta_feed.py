"""Delta Exchange candle feed adapter."""

from datetime import UTC, datetime

from backend.data_feeds.base import Candle
from backend.data_feeds.broker import BrokerDataFeed


class DeltaDataFeed(BrokerDataFeed):
    """Normalize candles from the independent Delta broker adapter."""

    def history(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[Candle]:
        rows = self.broker.candles(symbol, timeframe, start=start, end=end).get("bars", [])
        candles = [self._candle(row) for row in rows]
        if start:
            candles = [candle for candle in candles if candle.time_utc >= start.astimezone(UTC)]
        if end:
            candles = [candle for candle in candles if candle.time_utc <= end.astimezone(UTC)]
        return candles
