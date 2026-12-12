from types import SimpleNamespace

import pytest

from backend.brokers.mt5.gateway import orders, verification


def _patch_terminal(monkeypatch, fake):
    """submit() reaches MT5 through two separate imports of terminal(): one in
    orders.py for reads/writes, one in verification.py for verify_connection().
    Both must be patched or the real (unconfigured) terminal still gets hit."""
    monkeypatch.setattr(orders, "terminal", lambda: fake)
    monkeypatch.setattr(verification, "terminal", lambda: fake)


def _account_info():
    return SimpleNamespace(
        login=1, server="Demo", trade_mode=0, currency="USD", balance=0, equity=0
    )


def test_gateway_unknown_outcome_is_not_sent_twice(tmp_path, monkeypatch):
    monkeypatch.setenv("MT5_JOURNAL", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    monkeypatch.setenv("MT5_ACCOUNT_ID", "1")
    monkeypatch.setenv("MT5_SERVER", "Demo")
    sent = []
    selected = []
    fake = SimpleNamespace(
        terminal_info=lambda: SimpleNamespace(trade_allowed=True),
        account_info=_account_info,
        symbol_info=lambda symbol: SimpleNamespace(
            volume_min=0.01,
            volume_max=100,
            volume_step=0.01,
            filling_mode=2,
            digits=5,
            point=0.00001,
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
    _patch_terminal(monkeypatch, fake)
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


def test_pending_order_picks_limit_or_stop_by_price_and_skips_deviation(tmp_path, monkeypatch):
    monkeypatch.setenv("MT5_JOURNAL", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    monkeypatch.setenv("MT5_ACCOUNT_ID", "1")
    monkeypatch.setenv("MT5_SERVER", "Demo")
    requests = []
    fake = SimpleNamespace(
        terminal_info=lambda: SimpleNamespace(trade_allowed=True),
        account_info=_account_info,
        symbol_info=lambda symbol: SimpleNamespace(
            volume_min=0.01,
            volume_max=100,
            volume_step=0.01,
            filling_mode=2,
            digits=5,
            point=0.00001,
        ),
        symbol_select=lambda symbol, enable: None,
        symbol_info_tick=lambda symbol: SimpleNamespace(ask=1.10, bid=1.0999),
        order_check=lambda request: SimpleNamespace(retcode=0),
        # This broker server reports a placed pending order with
        # TRADE_RETCODE_DONE rather than the documented TRADE_RETCODE_PLACED.
        order_send=lambda request: (
            requests.append(request) or SimpleNamespace(retcode=10009, order=99)
        ),
        ORDER_FILLING_IOC=1,
        ORDER_FILLING_FOK=0,
        TRADE_ACTION_DEAL=1,
        TRADE_ACTION_PENDING=5,
        ORDER_TYPE_BUY=0,
        ORDER_TYPE_SELL=1,
        ORDER_TYPE_BUY_LIMIT=2,
        ORDER_TYPE_BUY_STOP=4,
        ORDER_TYPE_SELL_LIMIT=3,
        ORDER_TYPE_SELL_STOP=5,
        ORDER_TIME_GTC=0,
        TRADE_RETCODE_DONE=10009,
        TRADE_RETCODE_PLACED=10008,
    )
    _patch_terminal(monkeypatch, fake)
    base = {
        "strategy_id": "frontend-manual",
        "symbol": "EURUSD",
        "volume": ".01",
        "stop_loss": "0",
        "take_profit": "0",
    }

    result = orders.submit({**base, "request_id": "buy-limit", "action": "BUY", "price": "1.08"})
    assert result["status"] == "accepted"
    assert requests[-1]["type"] == fake.ORDER_TYPE_BUY_LIMIT
    assert requests[-1]["action"] == fake.TRADE_ACTION_PENDING
    assert "deviation" not in requests[-1]

    orders.submit({**base, "request_id": "buy-stop", "action": "BUY", "price": "1.12"})
    assert requests[-1]["type"] == fake.ORDER_TYPE_BUY_STOP

    orders.submit({**base, "request_id": "sell-limit", "action": "SELL", "price": "1.12"})
    assert requests[-1]["type"] == fake.ORDER_TYPE_SELL_LIMIT

    orders.submit({**base, "request_id": "sell-stop", "action": "SELL", "price": "1.08"})
    assert requests[-1]["type"] == fake.ORDER_TYPE_SELL_STOP


def test_close_uses_symbol_supported_filling_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("MT5_JOURNAL", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("MT5_ACCOUNT_ID", "1")
    monkeypatch.setenv("MT5_SERVER", "Demo")
    requests = []
    position = SimpleNamespace(ticket=42, symbol="EURUSD", type=0, volume=0.01)
    fake = SimpleNamespace(
        terminal_info=lambda: SimpleNamespace(trade_allowed=True),
        account_info=_account_info,
        positions_get=lambda ticket: [position],
        symbol_info=lambda symbol: SimpleNamespace(filling_mode=0),
        symbol_select=lambda symbol, enable: None,
        symbol_info_tick=lambda symbol: SimpleNamespace(ask=1.1, bid=1.0999),
        order_send=lambda request: requests.append(request) or SimpleNamespace(retcode=10009),
        ORDER_FILLING_FOK=0,
        ORDER_FILLING_IOC=1,
        ORDER_FILLING_RETURN=2,
        TRADE_ACTION_DEAL=1,
        ORDER_TYPE_BUY=0,
        ORDER_TYPE_SELL=1,
        TRADE_RETCODE_DONE=10009,
    )
    _patch_terminal(monkeypatch, fake)

    assert orders.position_action({"ticket": "42"}) == {"status": "completed"}
    assert requests[0]["type_filling"] == fake.ORDER_FILLING_RETURN


def test_close_reports_broker_retcode_without_retrying(tmp_path, monkeypatch):
    monkeypatch.setenv("MT5_JOURNAL", str(tmp_path / "gateway.sqlite3"))
    monkeypatch.setenv("MT5_ACCOUNT_ID", "1")
    monkeypatch.setenv("MT5_SERVER", "Demo")
    position = SimpleNamespace(ticket=42, symbol="EURUSD", type=0, volume=0.01)
    fake = SimpleNamespace(
        terminal_info=lambda: SimpleNamespace(trade_allowed=True),
        account_info=_account_info,
        positions_get=lambda ticket: [position],
        symbol_info=lambda symbol: SimpleNamespace(filling_mode=0),
        symbol_select=lambda symbol, enable: None,
        symbol_info_tick=lambda symbol: SimpleNamespace(ask=1.1, bid=1.0999),
        order_send=lambda request: SimpleNamespace(retcode=10030, comment="invalid fill"),
        ORDER_FILLING_RETURN=2,
        TRADE_ACTION_DEAL=1,
        ORDER_TYPE_BUY=0,
        ORDER_TYPE_SELL=1,
        TRADE_RETCODE_DONE=10009,
    )
    _patch_terminal(monkeypatch, fake)

    with pytest.raises(RuntimeError, match="retcode=10030"):
        orders.position_action({"ticket": "42"})
