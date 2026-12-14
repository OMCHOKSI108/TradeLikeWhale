"""Trailing and managed-stop behavior at the simple-engine boundary."""

from types import SimpleNamespace

import pandas as pd

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings

CONTRACT = Contract(
    size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)
TRAILING_PARAMS = SimpleNamespace(
    use_breakeven=False,
    use_trailing=True,
    trail_start_r=0.5,
    trail_atr_mult=1.0,
    trail_step_points=1.0,
)
BREAKEVEN_PARAMS = SimpleNamespace(
    use_breakeven=True,
    use_trailing=True,
    breakeven_r=0.5,
    breakeven_points=0.0,
    trail_start_r=3.0,
    trail_atr_mult=1.0,
    trail_step_points=1.0,
)


class Scripted:
    strategy_id = "script"

    def __init__(self, decisions: dict[int, Decision], params: object) -> None:
        self.decisions = decisions
        self.params = params

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame.reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        return self.decisions.get(index, Decision("HOLD"))


def frame(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=len(rows), freq="1h", tz="UTC"),
            "open": [row[0] for row in rows],
            "high": [row[1] for row in rows],
            "low": [row[2] for row in rows],
            "close": [row[3] for row in rows],
        }
    )


def settings() -> EngineSettings:
    return EngineSettings(
        symbol="XAUUSD",
        timeframe="1hr",
        strategy_id="script",
        regime="zero",
        initial_balance=10_000.0,
        sizing_mode="fixed",
        lot=1.0,
        risk_percent=1.0,
        contract=CONTRACT,
        min_history=0,
    )


def test_trailing_stop_exit_is_recorded_as_tsl_for_buy():
    rows = [(100.0, 100.5, 99.5, 100.0), (100.0, 105.5, 99.5, 105.0), (103.0, 103.5, 102.0, 103.0)]
    decider = Scripted(
        {0: Decision("BUY", 1.0, 2.0, 10.0), 1: Decision("HOLD", 1.0)}, TRAILING_PARAMS
    )
    trade = run_simple(frame(rows), decider, settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TSL"
    assert trade.exit_price == 103.0


def test_trailing_stop_exit_is_recorded_as_tsl_for_sell():
    rows = [(100.0, 100.5, 99.5, 100.0), (100.0, 100.5, 94.5, 95.0), (97.0, 97.5, 96.0, 97.0)]
    decider = Scripted(
        {0: Decision("SELL", 1.0, 2.0, 10.0), 1: Decision("HOLD", 1.0)}, TRAILING_PARAMS
    )
    trade = run_simple(frame(rows), decider, settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TSL"
    assert trade.exit_price == 97.0


def test_breakeven_stop_remains_an_sl_until_trailing_is_active():
    rows = [(100.0, 100.5, 99.5, 100.0), (100.0, 105.5, 99.5, 105.0), (99.0, 99.5, 98.0, 99.0)]
    decider = Scripted(
        {0: Decision("BUY", 1.0, 2.0, 10.0), 1: Decision("HOLD", 1.0)}, BREAKEVEN_PARAMS
    )
    trade = run_simple(frame(rows), decider, settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "SL"
    assert trade.exit_price == 99.0


def test_trailing_stop_does_not_move_back_on_a_pullback():
    rows = [
        (100.0, 100.5, 99.5, 100.0),
        (100.0, 105.5, 99.5, 105.0),
        (104.5, 104.8, 104.2, 103.5),
        (103.0, 103.5, 102.6, 103.0),
    ]
    decider = Scripted(
        {0: Decision("BUY", 1.0, 2.0, 10.0), 1: Decision("HOLD", 1.0)}, TRAILING_PARAMS
    )
    trade = run_simple(frame(rows), decider, settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TSL"
    assert trade.exit_price == 103.0
