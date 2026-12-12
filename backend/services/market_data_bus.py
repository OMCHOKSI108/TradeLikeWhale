"""Low-latency Redis transport for process-separated market-data consumers."""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import redis

from backend.brokers.delta.streaming import DeltaMarketData

DELTA_MARKET_DATA_HASH = "tlw:delta:market_data"
DELTA_MARKET_DATA_CHANNEL = "tlw:delta:market_data:updates"


def redis_client() -> redis.Redis | None:
    url = os.getenv("REDIS_URL")
    return redis.Redis.from_url(url, socket_connect_timeout=0.2, socket_timeout=1) if url else None


class MarketDataBus:
    def __init__(self, client: redis.Redis | None = None) -> None:
        self._client = client if client is not None else redis_client()

    def publish(self, record: DeltaMarketData) -> bool:
        if self._client is None:
            return False
        payload = serialize_record(record)
        encoded = json.dumps(payload, separators=(",", ":"))
        try:
            self._client.hset(DELTA_MARKET_DATA_HASH, record.symbol, encoded)
            self._client.publish(DELTA_MARKET_DATA_CHANNEL, encoded)
        except redis.RedisError:
            return False
        return True

    def snapshot(self, symbols: set[str] | None = None) -> list[dict[str, Any]]:
        if self._client is None:
            return []
        try:
            values = self._client.hgetall(DELTA_MARKET_DATA_HASH)
        except redis.RedisError:
            return []
        selected = symbols or set()
        result = []
        for raw_symbol, raw_payload in values.items():
            symbol = raw_symbol.decode() if isinstance(raw_symbol, bytes) else str(raw_symbol)
            if selected and symbol not in selected:
                continue
            try:
                result.append(json.loads(raw_payload))
            except (TypeError, json.JSONDecodeError):
                continue
        return sorted(result, key=lambda item: item.get("symbol", ""))


def serialize_record(record: DeltaMarketData) -> dict[str, Any]:
    payload = asdict(record)
    for key, value in payload.items():
        if isinstance(value, Decimal):
            payload[key] = str(value)
    payload["broker"] = "delta"
    payload["updated_at"] = datetime.now(UTC).isoformat()
    return payload
