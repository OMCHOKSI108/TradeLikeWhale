from datetime import UTC, datetime

import pytest

from backend.data_feeds.base import Candle


def test_candle_requires_utc_time_and_preserves_spread():
    candle = Candle(
        time_utc=datetime(2026, 12, 11, 9, 30, tzinfo=UTC),
        open=100,
        high=102,
        low=99,
        close=101,
        volume=12,
        spread=0.2,
    )

    assert candle.time_utc.tzinfo is UTC
    assert candle.spread == 0.2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"time_utc": datetime(2026, 12, 11, 9, 30)},
        {"time_utc": datetime(2026, 12, 11, 9, 30, tzinfo=UTC), "volume": -1},
        {"time_utc": datetime(2026, 12, 11, 9, 30, tzinfo=UTC), "spread": -1},
    ],
)
def test_candle_rejects_invalid_data(kwargs):
    values = {
        "time_utc": datetime(2026, 12, 11, 9, 30, tzinfo=UTC),
        "open": 100,
        "high": 102,
        "low": 99,
        "close": 101,
        "volume": 12,
        "spread": 0.2,
    }
    values.update(kwargs)

    with pytest.raises(ValueError):
        Candle(**values)
