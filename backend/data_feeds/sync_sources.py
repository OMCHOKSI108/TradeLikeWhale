"""Broker candle fetchers for incremental Delta and MT5 CSV sync."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Protocol

import httpx

from backend.brokers.delta.constants import TIMEFRAMES as DELTA_TIMEFRAMES
from backend.data_feeds.base import Candle
from backend.data_feeds.mt5_feed import Mt5DataFeed

TIMEFRAME_SECONDS = {
    "1min": 60,
    "3min": 180,
    "5min": 300,
    "15min": 900,
    "30min": 1800,
    "1hr": 3600,
    "2hr": 7200,
    "4hr": 14400,
    "6hr": 21600,
    "1day": 86400,
    "1week": 604800,
}


class CandleFetcher(Protocol):
    def fetch(
        self, symbol: str, timeframe: str, start: datetime, end: datetime
    ) -> list[Candle]: ...


class DeltaPublicFetcher:
    """Fetch public Delta Exchange OHLCV candles without trading credentials."""

    def __init__(self, base_url: str | None = None, client: httpx.Client | None = None) -> None:
        url = (base_url or os.getenv("DELTA_API_URL") or "https://api.india.delta.exchange").rstrip(
            "/"
        )
        self.client = client or httpx.Client(
            base_url=url,
            headers={"Accept": "application/json", "User-Agent": "tradelikewhale-sync"},
            timeout=httpx.Timeout(20, connect=5),
        )

    def fetch(self, symbol: str, timeframe: str, start: datetime, end: datetime) -> list[Candle]:
        resolution = DELTA_TIMEFRAMES[timeframe]
        response = self.client.get(
            "/v2/history/candles",
            params={
                "resolution": resolution,
                "symbol": symbol,
                "start": int(start.astimezone(UTC).timestamp()),
                "end": int(end.astimezone(UTC).timestamp()),
            },
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("success") is False:
            raise RuntimeError(f"Delta candle request failed: {payload.get('error', payload)}")
        rows = payload.get("result", [])
        candles = [
            Candle(
                time_utc=datetime.fromtimestamp(int(row["time"]), UTC),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume") or 0.0),
                spread=0.0,
            )
            for row in rows
        ]
        return sorted(candles, key=lambda c: c.time_utc)


class Mt5GatewayFetcher:
    """Fetch MT5 OHLCV candles through the authenticated HTTP terminal gateway."""

    def __init__(self, gateway_url: str | None = None, gateway_token: str | None = None) -> None:
        from backend.brokers.mt5.client.broker import GatewayBroker

        url = gateway_url or os.getenv("MT5_GATEWAY_URL", "")
        token = gateway_token or os.getenv("MT5_GATEWAY_TOKEN", "")
        if not url or not token:
            raise RuntimeError("MT5 sync requires MT5_GATEWAY_URL and MT5_GATEWAY_TOKEN")
        self.url = url
        broker = GatewayBroker(url, token)
        broker.client.timeout = httpx.Timeout(25.0, connect=3.0)
        self.feed = Mt5DataFeed(broker)

    def fetch(self, symbol: str, timeframe: str, start: datetime, end: datetime) -> list[Candle]:
        try:
            return self.feed.history(symbol, timeframe, start=start, end=end)
        except httpx.HTTPStatusError as error:
            hint = (
                "Ensure mt5-terminal and mt5-gateway are running and reachable "
                "(or pass --gateway-url)."
            )
            if error.response.status_code >= 500 and "mt5-gateway" in self.url:
                hint = (
                    "Ensure mt5-terminal is running and logged in "
                    "(run 'docker compose --profile container-mt5 up -d', or pass --gateway-url)."
                )
            raise RuntimeError(
                f"MT5 gateway request failed at {self.url}: {error}. {hint}"
            ) from error
        except httpx.HTTPError as error:
            raise RuntimeError(
                f"MT5 gateway request failed at {self.url}: {error}. "
                "Ensure mt5-terminal and mt5-gateway are running and reachable "
                "(or pass --gateway-url)."
            ) from error


def build_fetcher(source: str, *, gateway_url: str | None = None) -> CandleFetcher:
    if source == "delta":
        return DeltaPublicFetcher()
    if source == "mt5":
        return Mt5GatewayFetcher(gateway_url=gateway_url)
    raise ValueError(f"Unsupported sync source: {source}")


__all__ = [
    "TIMEFRAME_SECONDS",
    "CandleFetcher",
    "DeltaPublicFetcher",
    "Mt5GatewayFetcher",
    "build_fetcher",
]
