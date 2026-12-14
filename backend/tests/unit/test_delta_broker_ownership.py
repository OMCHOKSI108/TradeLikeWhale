"""Canonical ownership checks for the Delta broker adapter."""


def test_delta_broker_is_owned_by_backend_brokers():
    from backend.brokers.delta.broker import DeltaBroker

    assert DeltaBroker.__module__ == "backend.brokers.delta.broker"
