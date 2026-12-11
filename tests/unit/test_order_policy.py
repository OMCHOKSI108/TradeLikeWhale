import pytest

from backend.core.risk.orders import validate_order


def test_fixed_lot_is_preserved_and_bounds_are_enforced():
    assert validate_order("BUY", 1.1, 1.09, 1.12, 0.01, 0.01, 100, 0.01) == 0.01
    with pytest.raises(ValueError):
        validate_order("BUY", 1.1, 1.11, 1.12, 0.01, 0.01, 100, 0.01)
    with pytest.raises(ValueError):
        validate_order("SELL", 1.1, 1.12, 1.09, float("nan"), 0.01, 100, 0.01)
    with pytest.raises(ValueError):
        validate_order("BUY", 1.1, 1.09, 1.12, 0.001, 0.01, 100, 0.01)


def test_zero_stop_loss_or_take_profit_means_not_set():
    assert validate_order("BUY", 1.1, 0, 0, 0.01, 0.01, 100, 0.01) == 0.01
    assert validate_order("SELL", 1.1, 0, 0, 0.01, 0.01, 100, 0.01) == 0.01
    assert validate_order("BUY", 1.1, 1.09, 0, 0.01, 0.01, 100, 0.01) == 0.01
    with pytest.raises(ValueError):
        validate_order("BUY", 1.1, 1.11, 0, 0.01, 0.01, 100, 0.01)
