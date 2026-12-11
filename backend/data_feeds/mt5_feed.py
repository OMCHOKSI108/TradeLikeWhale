"""MT5 gateway candle feed adapter."""

from datetime import UTC, datetime, timedelta

from backend.data_feeds.base import Candle
from backend.data_feeds.broker import BrokerDataFeed


class Mt5DataFeed(BrokerDataFeed):
    """Normalize candles returned by the MT5 HTTP gateway adapter."""

    _SECONDS_PER_CANDLE = {
        "1min": 60,
        "5min": 300,
        "15min": 900,
        "30min": 1800,
        "1hr": 3600,
        "4hr": 14400,
        "1day": 86400,
    }

    def history(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[Candle]:
        if start is None or end is None:
            rows = self.broker.candles(symbol, timeframe, start=start, end=end).get("bars", [])
            candles = [self._candle(row) for row in rows]
        else:
            if start >= end:
                raise ValueError("MT5 candle start must be before end")
            chunk = timedelta(seconds=self._SECONDS_PER_CANDLE[timeframe] * 1000)
            current = start
            candles = []
            while current < end:
                chunk_end = min(current + chunk, end)
                rows = self.broker.candles(symbol, timeframe, start=current, end=chunk_end).get(
                    "bars", []
                )
                candles.extend(self._candle(row) for row in rows)
                current = chunk_end
            candles = list({candle.time_utc: candle for candle in candles}.values())
            candles.sort(key=lambda candle: candle.time_utc)
        if start:
            candles = [candle for candle in candles if candle.time_utc >= start.astimezone(UTC)]
        if end:
            candles = [candle for candle in candles if candle.time_utc <= end.astimezone(UTC)]
        return candles
