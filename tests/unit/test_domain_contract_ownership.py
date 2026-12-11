"""Canonical ownership checks for broker-neutral domain contracts."""


def test_trading_contracts_are_owned_by_backend_core():
    from backend.core.contracts.trading import Broker, OrderIntent, OrderResult

    assert Broker.__module__ == "backend.core.contracts.trading"
    assert OrderIntent.__module__ == "backend.core.contracts.trading"
    assert OrderResult.__module__ == "backend.core.contracts.trading"
