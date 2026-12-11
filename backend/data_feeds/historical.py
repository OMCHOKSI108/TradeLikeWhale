"""Historical CSV/Parquet feed backed by the canonical backtester loader."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from backend.data_feeds.base import Candle
from backtester.data import load_history


class HistoricalDataFeed:
    def __init__(self, data_dir: str | Path = "data") -> None:
        self.data_dir = Path(data_dir)

    def history(
        self,
        symbol: str,
        timeframe: str,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[Candle]:
        history = load_history(
            symbol,
            timeframe,
            data_dir=self.data_dir,
            start=start.isoformat() if start else None,
            end=end.isoformat() if end else None,
        )
        return [
            Candle(
                time_utc=row.ts.to_pydatetime(),
                open=float(row.open),
                high=float(row.high),
                low=float(row.low),
                close=float(row.close),
                volume=float(row.volume),
            )
            for row in history.frame.itertuples(index=False)
        ]

    def stream(self, symbol: str, timeframe: str) -> list[Candle]:
        return self.history(symbol, timeframe)
