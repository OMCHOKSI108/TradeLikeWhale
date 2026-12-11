"""Canonical ownership checks for broker-neutral order validation."""


def test_order_validation_is_owned_by_backend_core():
    from backend.core.risk.orders import validate_order

    assert validate_order.__module__ == "backend.core.risk.orders"
