from types import SimpleNamespace

from backend.brokers.mt5.client.broker import GatewayBroker
from backend.brokers.mt5.gateway import main as gateway_main
from backend.brokers.mt5.gateway import reads
from backend.tests.asgi_client import ASGIClient


def _fake_terminal():
    infos = {
        "EURUSD": SimpleNamespace(
            trade_mode=4,
            digits=5,
            description="Euro vs US Dollar",
            trade_tick_size=0.00001,
            trade_tick_value=1.0,
            volume_min=0.01,
            volume_max=100.0,
            volume_step=0.01,
        ),
        "GOLD.i#": SimpleNamespace(
            trade_mode=4,
            digits=2,
            description="Gold Spot",
            trade_tick_size=0.01,
            trade_tick_value=1.0,
            volume_min=0.01,
            volume_max=100.0,
            volume_step=0.01,
        ),
    }
    ticks = {
        "EURUSD": SimpleNamespace(bid=1.0854, ask=1.0856, last=0.0, time=1700000000),
        "GOLD.i#": SimpleNamespace(bid=2640.0, ask=2640.5, last=0.0, time=1700000000),
    }
    rates = {
        "EURUSD": [
            {"open": 1.0750, "close": 1.0800},
            {"open": 1.0801, "close": 1.0854},
        ],
        "GOLD.i#": [
            {"open": 2650.0, "close": 2640.0},
        ],
    }
    return SimpleNamespace(
        SYMBOL_TRADE_MODE_FULL=4,
        TIMEFRAME_D1=16408,
        symbol_info=lambda sym: infos.get(sym),
        symbol_select=lambda sym, enable: sym in infos,
        symbol_info_tick=lambda sym: ticks.get(sym),
        copy_rates_from_pos=lambda sym, tf, start, count: rates.get(sym),
    )


def test_reads_quotes_computes_daily_change_and_resolves_aliases(monkeypatch):
    monkeypatch.setattr(reads, "terminal", _fake_terminal)
    monkeypatch.setattr(reads.time, "time", lambda: 1700000001)
    result = reads.quotes(["EURUSD", "GOLD", "UNKNOWN_SYM"])
    assert len(result) == 3

    eur, gold, missing = result
    assert eur["symbol"] == "EURUSD"
    assert eur["broker_symbol"] == "EURUSD"
    assert eur["available"] is True
    assert eur["market_open"] is True
    assert eur["bid"] == 1.0854
    assert eur["ask"] == 1.0856
    assert eur["prev_close"] == 1.08
    assert round(eur["change"], 5) == 0.0054
    assert round(eur["change_percent"], 2) == 0.50

    assert gold["symbol"] == "GOLD"
    assert gold["broker_symbol"] == "GOLD.i#"
    assert gold["available"] is True
    assert gold["market_open"] is True
    assert gold["day_open"] == 2650.0
    assert round(gold["change"], 2) == -10.0
    assert round(gold["change_percent"], 2) == -0.38

    assert missing == {"symbol": "UNKNOWN_SYM", "available": False}


def test_reads_quotes_marks_old_ticks_closed(monkeypatch):
    monkeypatch.setattr(reads, "terminal", _fake_terminal)
    monkeypatch.setattr(reads.time, "time", lambda: 1700000301)

    result = reads.quotes(["EURUSD"])[0]

    assert result["available"] is True
    assert result["market_open"] is False


def test_gateway_quotes_endpoint_requires_token_and_returns_quotes(monkeypatch):
    monkeypatch.setenv("MT5_GATEWAY_TOKEN", "x" * 32)
    monkeypatch.setattr(reads, "terminal", _fake_terminal)
    client = ASGIClient(gateway_main.create_app())

    assert client.get("/v1/quotes", params={"symbols": "EURUSD"}).status_code == 422
    unauth = client.get(
        "/v1/quotes",
        params={"symbols": "EURUSD"},
        headers={"Authorization": "Bearer wrong"},
    )
    assert unauth.status_code == 401

    resp = client.get(
        "/v1/quotes",
        params={"symbols": "EURUSD,GOLD"},
        headers={"Authorization": f"Bearer {'x' * 32}"},
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert [item["symbol"] for item in payload] == ["EURUSD", "GOLD"]
    assert payload[1]["broker_symbol"] == "GOLD.i#"


def test_gateway_broker_quotes_calls_v1_quotes(monkeypatch):
    broker = GatewayBroker("http://gateway", "t" * 32)
    captured = {}

    def fake_read(path, **params):
        captured["path"] = path
        captured["params"] = params
        return [{"symbol": "EURUSD", "available": True, "price": 1.1}]

    monkeypatch.setattr(broker, "read", fake_read)
    out = broker.quotes(["EURUSD", "GOLD"])
    assert captured == {"path": "quotes", "params": {"symbols": "EURUSD,GOLD"}}
    assert out[0]["symbol"] == "EURUSD"
