from datetime import UTC, datetime

import pytest

from backend.data_feeds.base import Candle
from backend.data_feeds.cli import main


class FakeFeed:
    def history(self, symbol, timeframe, start=None, end=None):
        return [
            Candle(datetime(2025, 1, 1, tzinfo=UTC), 100, 101, 99, 100.5, 12, 0.2),
            Candle(datetime(2025, 1, 2, tzinfo=UTC), 100.5, 102, 100, 101, 14, 0.3),
        ]


def test_data_fetch_writes_canonical_source_layout_without_overwriting(tmp_path):
    output = tmp_path / "mt5" / "EURUSD" / "H1.csv"

    assert (
        main(
            [
                "data",
                "fetch",
                "--source",
                "mt5",
                "--symbol",
                "EURUSD",
                "--tf",
                "H1",
                "--output",
                str(output),
            ],
            feed=FakeFeed(),
        )
        == 0
    )
    assert output.read_text().splitlines() == [
        "time_utc,open,high,low,close,volume,spread",
        "2025-01-01T00:00:00+00:00,100.0,101.0,99.0,100.5,12.0,0.2",
        "2025-01-02T00:00:00+00:00,100.5,102.0,100.0,101.0,14.0,0.3",
    ]

    with pytest.raises(FileExistsError, match="already exists"):
        main(
            [
                "data",
                "fetch",
                "--source",
                "mt5",
                "--symbol",
                "EURUSD",
                "--tf",
                "H1",
                "--output",
                str(output),
            ],
            feed=FakeFeed(),
        )


def test_data_fetch_requires_explicit_overwrite(tmp_path):
    output = tmp_path / "data.csv"
    output.write_text("old\n")

    with pytest.raises(FileExistsError):
        main(
            [
                "data",
                "fetch",
                "--source",
                "delta",
                "--symbol",
                "BTCUSD",
                "--tf",
                "1h",
                "--output",
                str(output),
            ],
            feed=FakeFeed(),
        )
