from types import SimpleNamespace

from backend.brokers.mt5.gateway.order_policy import filling_mode, step_round


def test_step_round_respects_minimum_and_step() -> None:
    assert step_round(1.24, 0.1, 1.0, 2.0) == 1.2
    assert step_round(0.1, 0.1, 1.0, 2.0) == 1.0


def test_filling_mode_uses_symbol_bitmask() -> None:
    mt5 = SimpleNamespace(ORDER_FILLING_FOK=10, ORDER_FILLING_IOC=11, ORDER_FILLING_RETURN=12)
    assert filling_mode(mt5, SimpleNamespace(filling_mode=2)) == 11
    assert filling_mode(mt5, SimpleNamespace(filling_mode=0)) == 12
