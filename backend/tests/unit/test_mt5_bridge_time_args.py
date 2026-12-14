"""The RPyC bridge must convert datetimes for copy_rates_* calls.

The bridged MetaTrader5 build rejects ``datetime`` arguments with
``(-2, 'Invalid arguments')`` even though it accepts integer epoch seconds.
``copy_rates_from_pos`` always used integers, so only the range/date helpers
were broken; the gateway surfaced this as HTTP 503 "Market data unavailable".
"""

from datetime import UTC, datetime
from types import SimpleNamespace

from backend.brokers.mt5.gateway.session import _BridgeModule


def _bridge(module):
    bridge = object.__new__(_BridgeModule)
    bridge._module = module
    return bridge


def test_bridge_converts_datetime_bounds_to_epoch_seconds():
    captured = {}

    def copy_rates_range(symbol, timeframe, start, end):
        captured.update(symbol=symbol, timeframe=timeframe, start=start, end=end)
        return []

    bridge = _bridge(SimpleNamespace(copy_rates_range=copy_rates_range))
    start = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    end = datetime(2026, 12, 2, 0, 0, tzinfo=UTC)

    bridge.copy_rates_range("EURUSD", 16385, start, end)

    assert captured == {
        "symbol": "EURUSD",
        "timeframe": 16385,
        "start": int(start.timestamp()),
        "end": int(end.timestamp()),
    }


def test_bridge_converts_copy_rates_from_datetime():
    captured = {}

    def copy_rates_from(symbol, timeframe, start, count):
        captured.update(symbol=symbol, timeframe=timeframe, start=start, count=count)
        return []

    bridge = _bridge(SimpleNamespace(copy_rates_from=copy_rates_from))
    start = datetime(2026, 11, 1, 0, 0, tzinfo=UTC)

    bridge.copy_rates_from("EURUSD", 16385, start, 10)

    assert captured == {
        "symbol": "EURUSD",
        "timeframe": 16385,
        "start": int(start.timestamp()),
        "count": 10,
    }


def test_bridge_leaves_non_datetime_arguments_untouched():
    captured = {}

    def copy_rates_range(symbol, timeframe, start, end):
        captured.update(start=start, end=end)
        return []

    bridge = _bridge(SimpleNamespace(copy_rates_range=copy_rates_range))
    bridge.copy_rates_range("EURUSD", 1, 100, 200)

    assert captured == {"start": 100, "end": 200}
