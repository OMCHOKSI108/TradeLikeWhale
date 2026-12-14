"""The simple backtester must call the same decision code the worker calls."""

import pandas as pd
import pytest

from backend.tests.unit.backtest_support import make_frame
from backtester.simple.decision import Decision, from_runtime
from backtester.simple.strategies import TrendlineDecider

PARAMS = {
    "length": 5,
    "sl_atr_period": 5,
    "trail_atr_period": 5,
    "ema_period": 10,
    "trend_filter": "off",
    "rr": 2.0,
    "sl_atr_mult": 1.0,
    "use_breakeven": False,
    "use_trailing": False,
    "no_trade_weekdays": [],
}


@pytest.fixture(scope="module")
def frame() -> pd.DataFrame:
    return make_frame(n=420, seed=11)


def test_prepare_does_not_mutate_the_input(frame):
    before = frame.copy(deep=True)
    TrendlineDecider(PARAMS).prepare(frame)
    pd.testing.assert_frame_equal(frame, before)


def test_bar_decision_ignores_future_rows(frame):
    decider = TrendlineDecider(PARAMS)
    prepared = decider.prepare(frame)
    for index in (200, 261, 419):
        truncated = decider.prepare(frame.iloc[: index + 1])
        assert decider.at(prepared, index) == decider.at(truncated, index)


def test_loop_decision_matches_the_live_call(frame):
    """``decide(frame)`` evaluates the last closed bar (``-2``)."""
    decider = TrendlineDecider(PARAMS)
    prepared = decider.prepare(frame)
    for length in (210, 300, 420):
        window = frame.iloc[:length]
        assert decider.live(window) == decider.at(prepared, length - 2)


def test_no_decision_before_minimum_history(frame):
    decider = TrendlineDecider(PARAMS)
    prepared = decider.prepare(frame)
    assert decider.at(prepared, 0) == Decision("HOLD")
    assert decider.at(prepared, 197) == Decision("HOLD")


def test_entry_decisions_carry_positive_distances(frame):
    decider = TrendlineDecider(PARAMS)
    prepared = decider.prepare(frame)
    entries = [decider.at(prepared, i) for i in range(200, len(prepared))]
    for decision in entries:
        if decision.is_entry:
            assert decision.sl_distance and decision.sl_distance > 0
            assert decision.tp_distance and decision.tp_distance > decision.sl_distance


def test_malformed_runtime_payload_never_invents_a_stop():
    assert from_runtime({"action": "BUY", "atr": 1.0}) == Decision("HOLD", 1.0)
    assert from_runtime({"action": "sideways"}) == Decision("HOLD")
    assert from_runtime(None) == Decision("HOLD")
    assert from_runtime({"action": "SELL", "atr": 2.0, "sl_distance": 1.0, "tp_distance": 3.0}) == (
        Decision("SELL", 2.0, 1.0, 3.0)
    )


def test_entry_without_levels_is_invalid():
    with pytest.raises(ValueError):
        Decision("BUY", 1.0)
    with pytest.raises(ValueError):
        Decision("SELL", 1.0, -1.0, 2.0)
