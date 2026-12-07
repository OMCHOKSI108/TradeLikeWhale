from types import SimpleNamespace

import pytest

from integrations.mt5.gateway import orders


def test_gateway_unknown_outcome_is_not_sent_twice(tmp_path, monkeypatch):
    monkeypatch.setenv("MT5_JOURNAL", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    sent = []
    selected = []
    fake = SimpleNamespace(
        symbol_info=lambda symbol: SimpleNamespace(
            volume_min=0.01, volume_max=100, volume_step=0.01, filling_mode=2, digits=5
        ),
        symbol_select=lambda symbol, enable: selected.append((symbol, enable)),
        symbol_info_tick=lambda symbol: SimpleNamespace(ask=1.1, bid=1.0999),
        order_check=lambda request: SimpleNamespace(retcode=0),
        order_send=lambda request: sent.append(request),
        ORDER_FILLING_IOC=1,
        ORDER_FILLING_FOK=0,
        TRADE_ACTION_DEAL=1,
        ORDER_TYPE_BUY=0,
        ORDER_TYPE_SELL=1,
        ORDER_TIME_GTC=0,
        TRADE_RETCODE_DONE=10009,
    )
    monkeypatch.setattr(orders, "terminal", lambda: fake)
    payload = {
        "request_id": "one",
        "strategy_id": "ensemble",
        "symbol": "EURUSD",
        "action": "BUY",
        "volume": ".01",
        "stop_loss": "1.09",
        "take_profit": "1.12",
    }
    assert orders.submit(payload)["status"] == "unknown"
    assert orders.submit(payload)["status"] == "unknown"
    assert len(sent) == 1
    assert selected == [("EURUSD", True), ("EURUSD", True)]
    with pytest.raises(ValueError):
        orders.submit({**payload, "volume": ".02"})


def test_gateway_mutations_default_to_disabled(monkeypatch):
    monkeypatch.delenv("ALLOW_LIVE_TRADING", raising=False)
    with pytest.raises(PermissionError):
        orders.authorized()
