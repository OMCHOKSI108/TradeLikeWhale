from datetime import UTC, datetime, timedelta

from backend.data_feeds.delta_feed import DeltaDataFeed
from backend.data_feeds.mt5_feed import Mt5DataFeed


class FakeBroker:
    def candles(self, symbol: str, timeframe: str, **_range) -> dict:
        return {
            "bars": [
                {"time": 1760000000, "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 4}
            ]
        }


def test_delta_and_mt5_feeds_share_candle_normalization_without_sharing_adapters() -> None:
    delta = DeltaDataFeed(FakeBroker())
    mt5 = Mt5DataFeed(FakeBroker())

    assert delta.history("BTCUSD", "1min") == mt5.history("BTCUSD", "1min")
    assert delta.history("BTCUSD", "1min")[0].time_utc.tzinfo is not None
    assert delta.__class__ is not mt5.__class__


def test_delta_feed_forwards_explicit_history_range_to_delta_adapter():
    seen = []

    class RangeBroker:
        def candles(self, symbol, timeframe, *, start=None, end=None):
            seen.append((symbol, timeframe, start, end))
            return {"bars": []}

    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)
    DeltaDataFeed(RangeBroker()).history("BTCUSD", "1min", start, end)

    assert seen == [("BTCUSD", "1min", start, end)]


def test_mt5_feed_forwards_explicit_history_range_to_gateway_adapter():
    seen = []

    class RangeBroker:
        def candles(self, symbol, timeframe, *, start=None, end=None):
            seen.append((symbol, timeframe, start, end))
            return {"bars": []}

    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)
    Mt5DataFeed(RangeBroker()).history("EURUSD", "1hr", start, end)

    assert seen == [("EURUSD", "1hr", start, end)]


def test_mt5_feed_chunks_long_history_ranges_at_terminal_window():
    calls = []

    class RangeBroker:
        def candles(self, symbol, timeframe, *, start=None, end=None):
            calls.append((symbol, timeframe, start, end))
            return {"bars": []}

    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = start + timedelta(minutes=2500)
    Mt5DataFeed(RangeBroker()).history("EURUSD", "1min", start, end)

    assert len(calls) == 3
    assert calls[0] == ("EURUSD", "1min", start, start + timedelta(minutes=1000))
    assert calls[-1][-1] == end
