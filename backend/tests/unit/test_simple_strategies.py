"""Every registered bundle must run through its own live decision code."""

import pandas as pd
import pytest

from backend.tests.unit.backtest_support import PARAMS, make_frame
from backtester.simple.decision import Decision
from backtester.simple.strategies import EnsembleDecider, build_decider
from strategies.registry import names


@pytest.fixture(scope="module")
def frame() -> pd.DataFrame:
    return make_frame(n=420, seed=11)


def test_every_registered_bundle_builds_a_decider():
    for name in names():
        decider = build_decider(name, dict(PARAMS))
        assert decider.strategy_id == name
        assert decider.min_history > 0


def test_unknown_strategy_names_the_registered_bundles():
    with pytest.raises(ValueError, match="registered bundles"):
        build_decider("DoesNotExist", dict(PARAMS))


def test_ensemble_prepare_does_not_mutate_the_input(frame):
    before = frame.copy(deep=True)
    EnsembleDecider("EnsembleBestStrategy", dict(PARAMS)).prepare(frame)
    pd.testing.assert_frame_equal(frame, before)


@pytest.mark.parametrize("length", [60, 100, 200, 420])
def test_ensemble_loop_decision_matches_the_live_call(frame, length):
    """``decide(frame)`` evaluates the last closed bar (``-2``)."""
    decider = EnsembleDecider("EnsembleBestStrategy", dict(PARAMS))
    prepared = decider.prepare(frame)
    assert decider.live(frame.iloc[:length]) == decider.at(prepared, length - 2)


def test_ensemble_holds_before_warmup(frame):
    decider = EnsembleDecider("EnsembleBestStrategy", dict(PARAMS))
    prepared = decider.prepare(frame)
    for index in (0, decider.warmup - 1):
        assert decider.at(prepared, index) == Decision("HOLD")


def test_ensemble_entries_use_the_strategy_stop_multipliers(frame):
    decider = EnsembleDecider("EnsembleBestStrategy", dict(PARAMS))
    prepared = decider.prepare(frame)
    entries = [decider.at(prepared, index) for index in range(len(prepared))]
    found = [decision for decision in entries if decision.is_entry]
    assert found
    for decision in found:
        assert decision.sl_distance == pytest.approx(PARAMS["sl_atr"] * decision.atr)
        assert decision.tp_distance == pytest.approx(PARAMS["tp_atr"] * decision.atr)
