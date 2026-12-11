"""Canonical ownership checks for the MT5 gateway HTTP client."""


def test_mt5_gateway_client_is_owned_by_backend_brokers():
    from backend.brokers.mt5.client.broker import GatewayBroker

    assert GatewayBroker.__module__ == "backend.brokers.mt5.client.broker"
