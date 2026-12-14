from __future__ import annotations

import time

import pytest

from backend.brokers.mt5.gateway.streaming import LatestTickCache, Tick, TickStream


def tick(symbol: str, time_msc: int, sequence: int) -> Tick:
    return Tick(
        symbol=symbol,
        bid=1.1 + sequence / 10_000,
        ask=1.2 + sequence / 10_000,
        last=0.0,
        time_msc=time_msc,
        received_at_ns=time.monotonic_ns(),
        sequence=sequence,
    )


def test_cache_keeps_latest_tick_and_rejects_duplicate_or_out_of_order_ticks():
    cache = LatestTickCache()
    current = tick("EURUSD", 100, 2)

    assert cache.update(current) is True
    assert cache.update(tick("EURUSD", 100, 2)) is False
    assert cache.update(tick("EURUSD", 99, 3)) is False
    assert cache.latest("EURUSD") == current


def test_cache_isolated_by_symbol_and_reports_stale_ticks():
    cache = LatestTickCache(stale_after_seconds=1.0)
    eur = tick("EURUSD", 100, 1)
    btc = tick("BTCUSD", 100, 1)

    cache.update(eur)
    cache.update(btc)

    assert cache.snapshot({"EURUSD", "BTCUSD"}) == {"EURUSD": eur, "BTCUSD": btc}
    assert cache.is_stale("EURUSD", now_ns=eur.received_at_ns + 999_999_999) is False
    assert cache.is_stale("EURUSD", now_ns=eur.received_at_ns + 1_000_000_001) is True


def test_stream_sends_snapshot_only_for_subscribed_symbols_and_bounds_queue():
    stream = TickStream(queue_size=1)
    stream.cache.update(tick("EURUSD", 100, 1))
    stream.cache.update(tick("BTCUSD", 100, 1))
    client = stream.subscribe({"EURUSD"})

    assert client.drain() == [stream.cache.latest("EURUSD")]
    stream.publish(tick("BTCUSD", 101, 2))
    stream.publish(tick("EURUSD", 101, 2))
    stream.publish(tick("EURUSD", 102, 3))

    assert client.drain() == [stream.cache.latest("EURUSD")]
    assert client.dropped == 1
    assert stream.metrics() == {
        "accepted_ticks": 3,
        "rejected_ticks": 0,
        "dispatched_ticks": 2,
        "connected_clients": 1,
        "dropped_ticks": 1,
    }


def test_tick_validation_rejects_invalid_market_data():
    with pytest.raises(ValueError, match="positive bid"):
        Tick(
            symbol="EURUSD",
            bid=0,
            ask=1.2,
            last=0,
            time_msc=1,
            received_at_ns=1,
            sequence=1,
        )
