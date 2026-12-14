from datetime import UTC, datetime
from types import SimpleNamespace

import numpy as np

from backend.brokers.mt5.client.broker import GatewayBroker
from backend.brokers.mt5.gateway import main as gateway_main
from backend.brokers.mt5.gateway import reads
from backend.tests.asgi_client import ASGIClient
from backend.tests.unit.test_gateway_quotes import _fake_terminal


def test_gateway_broker_candles_forwards_explicit_utc_range(monkeypatch):
    broker = GatewayBroker("http://gateway", "t" * 32)
    captured = {}

    def fake_read(path, **params):
        captured.update(path=path, params=params)
        return {"bars": []}

    monkeypatch.setattr(broker, "read", fake_read)
    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)
    broker.candles("EURUSD", "1hr", start=start, end=end)

    assert captured == {
        "path": "candles",
        "params": {
            "symbol": "EURUSD",
            "timeframe": "1hr",
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
    }


def test_gateway_reads_candles_uses_copy_rates_range(monkeypatch):
    fake = _fake_terminal()
    captured = {}
    fake.TIMEFRAME_H1 = 16385

    def copy_rates_range(symbol, timeframe, start, end):
        captured.update(symbol=symbol, timeframe=timeframe, start=start, end=end)
        return np.array(
            [(1765445400, 1.0, 2.0, 0.5, 1.5, 4)],
            dtype=[
                ("time", "i8"),
                ("open", "f8"),
                ("high", "f8"),
                ("low", "f8"),
                ("close", "f8"),
                ("tick_volume", "i8"),
            ],
        )

    fake.copy_rates_range = copy_rates_range
    monkeypatch.setattr(reads, "terminal", lambda: fake)
    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)
    result = reads.candles("EURUSD", "1hr", start=start, end=end)

    assert captured == {"symbol": "EURUSD", "timeframe": 16385, "start": start, "end": end}
    assert result["bars"][0]["close"] == 1.5


def test_gateway_reads_candles_resolves_broker_symbol_alias(monkeypatch):
    import numpy as np

    captured = {}
    fake = SimpleNamespace(
        SYMBOL_TRADE_MODE_FULL=4,
        TIMEFRAME_M1=1,
        symbol_info=lambda symbol: SimpleNamespace(trade_mode=4) if symbol == "BTCUSD" else None,
        symbol_select=lambda symbol, enabled: True,
        symbol_info_tick=lambda symbol: SimpleNamespace(bid=100.0, ask=101.0, time=1),
        copy_rates_from_pos=lambda symbol, timeframe, start, count: (
            captured.update(symbol=symbol, timeframe=timeframe)
            or np.array(
                [(1, 99.0, 102.0, 98.0, 100.0, 1)],
                dtype=[
                    ("time", "i8"),
                    ("open", "f8"),
                    ("high", "f8"),
                    ("low", "f8"),
                    ("close", "f8"),
                    ("tick_volume", "i8"),
                ],
            )
        ),
    )
    monkeypatch.setattr(reads, "terminal", lambda: fake)

    result = reads.candles("BTCUSD#", "1min")

    assert captured == {"symbol": "BTCUSD", "timeframe": 1}
    assert result["bars"][0]["close"] == 100.0


def test_gateway_candles_endpoint_forwards_date_range(monkeypatch):
    monkeypatch.setenv("MT5_GATEWAY_TOKEN", "x" * 32)
    captured = {}
    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)

    def fake_candles(symbol, timeframe, *, start=None, end=None):
        captured.update(symbol=symbol, timeframe=timeframe, start=start, end=end)
        return {"bars": []}

    monkeypatch.setattr(reads, "candles", fake_candles)
    client = ASGIClient(gateway_main.create_app())
    response = client.get(
        "/v1/candles",
        params={
            "symbol": "EURUSD",
            "timeframe": "1hr",
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {'x' * 32}"},
    )

    assert response.status_code == 200
    assert captured == {"symbol": "EURUSD", "timeframe": "1hr", "start": start, "end": end}
