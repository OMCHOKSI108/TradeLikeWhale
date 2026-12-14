from decimal import Decimal

from backend.brokers.delta.streaming import DeltaMarketDataCache, subscription_message


def test_ob_l1_updates_bid_ask_without_erasing_trade_or_ticker_fields():
    cache = DeltaMarketDataCache()
    assert cache.apply({"type": "trades", "sy": "BTCUSD", "p": "100.125", "t": 10, "ts": 11})
    assert cache.apply(
        {
            "type": "ticker",
            "sy": "BTCUSD",
            "open": "99",
            "high": "102",
            "low": "98",
            "volume": "123.4",
            "ltp_change_24h": "1.25",
            "ts": 12,
        }
    )
    assert cache.apply(
        {
            "type": "ob_l1",
            "sy": "BTCUSD",
            "bp": "100.0",
            "ap": "100.25",
            "bs": "2",
            "as": "3",
            "lts": 13,
            "ts": 14,
        }
    )

    record = cache.snapshot()["BTCUSD"]
    assert record.last_price == Decimal("100.125")
    assert record.bid == Decimal("100.0")
    assert record.ask == Decimal("100.25")
    assert record.spread == Decimal("0.25")
    assert record.day_change_percent == Decimal("1.25")
    assert record.high_24h == Decimal("102")
    assert record.volume_24h == Decimal("123.4")
    assert record.orderbook_timestamp == 13
    assert record.trade_timestamp == 10
    assert record.ticker_timestamp == 12
    assert record.status == "LIVE"


def test_duplicate_and_out_of_order_channel_events_are_ignored():
    cache = DeltaMarketDataCache()
    event = {"type": "trades", "sy": "BTCUSD", "p": "100", "t": 10, "ts": 11}

    assert cache.apply(event) is True
    assert cache.apply(event | {"p": "101"}) is False
    assert cache.apply(event | {"p": "99", "t": 9, "ts": 12}) is False
    assert cache.snapshot()["BTCUSD"].last_price == Decimal("100")


def test_ticker_parses_delta_nested_payload():
    cache = DeltaMarketDataCache()

    assert cache.apply(
        {
            "type": "ticker",
            "sy": "BTCUSD",
            "ts": 200,
            "m24hc": "2.2023",
            "ohlc": [46609.5, 47829.0, 45630.5, 47610.5],
        },
        received_at_ns=2_000,
    )

    record = cache.snapshot()["BTCUSD"]
    assert record.day_change == Decimal("1001.0")
    assert record.day_change_percent == Decimal("2.2023")
    assert record.high_24h == Decimal("47829.0")
    assert record.low_24h == Decimal("45630.5")


def test_invalid_messages_are_rejected_and_stale_symbols_are_not_live():
    cache = DeltaMarketDataCache(stale_after_seconds=1)

    assert cache.apply({"type": "ob_l1", "sy": "BTCUSD", "bp": "bad"}) is False
    assert cache.apply({"type": "unknown", "sy": "BTCUSD", "ts": 1}) is False
    assert cache.apply(
        {"type": "trades", "sy": "BTCUSD", "p": "100", "t": 10, "ts": 11},
        received_at_ns=1_000_000_000,
    )
    assert cache.status("BTCUSD", now_ns=2_000_000_001) == "STALE"


def test_subscription_message_requests_all_required_delta_channels():
    message = subscription_message({"BTCUSD", "ETHUSD"})

    assert message == {
        "type": "subscribe",
        "payload": {
            "channels": [
                {"name": "ob_l1", "symbols": ["BTCUSD", "ETHUSD"]},
                {"name": "trades", "symbols": ["BTCUSD", "ETHUSD"]},
                {"name": "ticker", "symbols": ["BTCUSD", "ETHUSD"]},
            ]
        },
    }
