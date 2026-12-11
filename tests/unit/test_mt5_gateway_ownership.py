"""Canonical ownership checks for the native MT5 gateway boundary."""


def test_mt5_gateway_is_owned_by_backend_brokers():
    from backend.brokers.mt5.gateway import main

    assert main.__name__ == "backend.brokers.mt5.gateway.main"
