"""Broker-neutral primitives for the MT5 market-data stream.

This module intentionally has no MT5 or network dependency. The gateway ingress and
WebSocket layers can use these primitives without coupling price delivery to order
execution or persistence.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from time import monotonic_ns


@dataclass(frozen=True, slots=True)
class Tick:
    symbol: str
    bid: float
    ask: float
    last: float
    time_msc: int
    received_at_ns: int
    sequence: int

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol is required")
        if self.bid <= 0:
            raise ValueError("positive bid is required")
        if self.ask <= 0:
            raise ValueError("positive ask is required")
        if self.ask < self.bid:
            raise ValueError("ask must not be below bid")
        if self.time_msc < 0:
            raise ValueError("non-negative time_msc is required")
        if self.received_at_ns <= 0:
            raise ValueError("positive received_at_ns is required")
        if self.sequence < 0:
            raise ValueError("non-negative sequence is required")


class LatestTickCache:
    def __init__(self, *, stale_after_seconds: float = 15.0) -> None:
        if stale_after_seconds <= 0:
            raise ValueError("stale_after_seconds must be positive")
        self._stale_after_ns = int(stale_after_seconds * 1_000_000_000)
        self._ticks: dict[str, Tick] = {}

    def update(self, value: Tick) -> bool:
        current = self._ticks.get(value.symbol)
        if current is not None and (value.time_msc, value.sequence) <= (
            current.time_msc,
            current.sequence,
        ):
            return False
        self._ticks[value.symbol] = value
        return True

    def latest(self, symbol: str) -> Tick | None:
        return self._ticks.get(symbol)

    def snapshot(self, symbols: set[str] | None = None) -> dict[str, Tick]:
        if symbols is None:
            return dict(self._ticks)
        return {symbol: self._ticks[symbol] for symbol in symbols if symbol in self._ticks}

    def is_stale(self, symbol: str, *, now_ns: int | None = None) -> bool:
        value = self.latest(symbol)
        if value is None:
            return True
        now = monotonic_ns() if now_ns is None else now_ns
        return now - value.received_at_ns > self._stale_after_ns


class TickClient:
    def __init__(self, symbols: set[str], queue_size: int) -> None:
        self.symbols = set(symbols)
        self._queue: deque[Tick] = deque(maxlen=queue_size)
        self.dropped = 0

    def enqueue(self, value: Tick) -> None:
        if len(self._queue) == self._queue.maxlen:
            self._queue.popleft()
            self.dropped += 1
        self._queue.append(value)

    def drain(self) -> list[Tick]:
        values = list(self._queue)
        self._queue.clear()
        return values


class TickStream:
    def __init__(self, *, queue_size: int = 64, stale_after_seconds: float = 15.0) -> None:
        if queue_size < 1:
            raise ValueError("queue_size must be positive")
        self.cache = LatestTickCache(stale_after_seconds=stale_after_seconds)
        self._queue_size = queue_size
        self._clients: set[TickClient] = set()
        self._accepted_ticks = 0
        self._rejected_ticks = 0
        self._dispatched_ticks = 0

    def subscribe(self, symbols: set[str]) -> TickClient:
        client = TickClient(symbols, self._queue_size)
        for value in self.cache.snapshot(symbols).values():
            client.enqueue(value)
        self._clients.add(client)
        return client

    def unsubscribe(self, client: TickClient) -> None:
        self._clients.discard(client)

    def publish(self, value: Tick) -> bool:
        if not self.cache.update(value):
            self._rejected_ticks += 1
            return False
        self._accepted_ticks += 1
        for client in tuple(self._clients):
            if value.symbol in client.symbols:
                client.enqueue(value)
                self._dispatched_ticks += 1
        return True

    def metrics(self) -> dict[str, int]:
        return {
            "accepted_ticks": self._accepted_ticks,
            "rejected_ticks": self._rejected_ticks,
            "dispatched_ticks": self._dispatched_ticks,
            "connected_clients": len(self._clients),
            "dropped_ticks": sum(client.dropped for client in self._clients),
        }
