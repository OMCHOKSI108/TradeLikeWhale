from datetime import UTC, datetime

import pandas as pd

from backend.data_feeds.historical import HistoricalDataFeed


def test_historical_feed_emits_candles_from_canonical_loader(tmp_path) -> None:
    folder = tmp_path / "1min_time"
    folder.mkdir()
    pd.DataFrame(
        {
            "ts": pd.date_range("2026-01-01", periods=2, freq="min", tz="UTC"),
            "open": [1.0, 1.1],
            "high": [1.1, 1.2],
            "low": [0.9, 1.0],
            "close": [1.05, 1.15],
            "volume": [10, 11],
        }
    ).to_csv(folder / "BTCUSD_1min.csv", index=False)

    feed = HistoricalDataFeed(tmp_path)
    candles = feed.history("BTCUSD", "1min")

    assert len(candles) == 2
    assert candles[0].time_utc == datetime(2026, 1, 1, tzinfo=UTC)
    assert feed.stream("BTCUSD", "1min") == candles
