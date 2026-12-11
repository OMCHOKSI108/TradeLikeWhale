from types import SimpleNamespace

import pytest

from backend.brokers.mt5.gateway import orders, verification


def _fake(trade_mode):
    return SimpleNamespace(
        terminal_info=lambda: SimpleNamespace(trade_allowed=True),
        account_info=lambda: SimpleNamespace(
            login=1,
            server="Broker-Server",
            trade_mode=trade_mode,
            currency="USD",
            balance=1000.0,
            equity=1000.0,
        ),
    )


@pytest.fixture
def identity(monkeypatch):
    monkeypatch.setenv("MT5_ACCOUNT_ID", "1")
    monkeypatch.setenv("MT5_SERVER", "Broker-Server")


@pytest.fixture
def patch_terminal(monkeypatch):
    def apply(trade_mode):
        fake = _fake(trade_mode)
        monkeypatch.setattr(verification, "terminal", lambda: fake)
        monkeypatch.setattr(orders, "terminal", lambda: fake)
        return fake

    return apply


def test_demo_account_works_without_live_switch(identity, patch_terminal, monkeypatch):
    monkeypatch.delenv("ALLOW_LIVE_TRADING", raising=False)
    patch_terminal(verification.DEMO)
    result = verification.verify_connection()
    assert result["trade_mode"] == "DEMO"
    assert result["live_trading_enabled"] is False
    assert orders.authorized_close()["trade_mode"] == "DEMO"


def test_real_account_requires_explicit_switch(identity, patch_terminal, monkeypatch):
    patch_terminal(verification.REAL)
    monkeypatch.delenv("ALLOW_LIVE_TRADING", raising=False)
    with pytest.raises(PermissionError):
        verification.verify_connection()
    with pytest.raises(PermissionError):
        orders.authorized_close()

    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    assert verification.verify_connection()["trade_mode"] == "REAL"
    assert orders.authorized_close()["trade_mode"] == "REAL"


def test_contest_accounts_are_rejected(identity, patch_terminal, monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    patch_terminal(verification.CONTEST)
    with pytest.raises(RuntimeError):
        verification.verify_connection()


def test_account_identity_must_match(identity, patch_terminal, monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "true")
    patch_terminal(verification.DEMO)
    monkeypatch.setenv("MT5_ACCOUNT_ID", "2")
    with pytest.raises(RuntimeError):
        verification.verify_connection()
