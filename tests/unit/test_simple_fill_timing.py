"""Signals come from closed bars and fill at the next bar's open."""

from types import SimpleNamespace

import pandas as pd
import pytest

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings

CONTRACT = Contract(
    size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)
PARAMS = SimpleNamespace(use_breakeven=False, use_trailing=False)


class Scripted:
    """Deterministic stand-in for a strategy adapter."""

    strategy_id = "script"
    params = PARAMS

    def __init__(self, decisions: dict[int, Decision]) -> None:
        self.decisions = decisions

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


def settings(**overrides) -> EngineSettings:
    values = {
        "symbol": "XAUUSD",
        "timeframe": "1hr",
        "strategy_id": "script",
        "regime": "zero",
        "initial_balance": 10_000.0,
        "sizing_mode": "fixed",
        "lot": 1.0,
        "risk_percent": 1.0,
        "contract": CONTRACT,
        "min_history": 0,
    }
    values.update(overrides)
    return EngineSettings(**values)


ROWS = [
    (100.0, 101.0, 99.0, 100.5),
    (100.5, 103.0, 100.0, 102.0),
    (102.0, 104.0, 101.0, 103.0),
    (103.0, 105.0, 102.0, 104.0),
    (104.0, 106.0, 103.0, 105.0),
]


def test_entry_fills_at_next_bar_open():
    decisions = {1: Decision("BUY", 1.0, 2.0, 5.0)}
    result = run_simple(frame(ROWS), Scripted(decisions), settings(), zero_costs())
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.entry_time == "2025-01-01T02:00:00+00:00"
    assert trade.entry_price == ROWS[2][0]


def test_no_fill_before_the_next_bar():
    result = run_simple(
        frame(ROWS), Scripted({1: Decision("BUY", 1, 2.0, 5.0)}), settings(), zero_costs()
    )
    snapshots = {snap["bar"]: snap for snap in result.snapshots}
    assert snapshots[1]["open_positions"] == 0
    assert snapshots[2]["open_positions"] == 1


def test_last_bar_signal_is_dropped():
    last = len(ROWS) - 1
    result = run_simple(
        frame(ROWS), Scripted({last: Decision("BUY", 1, 2.0, 5.0)}), settings(), zero_costs()
    )
    assert result.trades == []


def test_hold_does_nothing():
    result = run_simple(frame(ROWS), Scripted({}), settings(), zero_costs())
    assert result.trades == []
    assert all(snap["open_positions"] == 0 for snap in result.snapshots)


def test_position_is_held_against_an_opposite_signal():
    rows = ROWS + [(105.0, 107.0, 104.0, 106.0), (106.0, 108.0, 105.0, 107.0)]
    decisions = {1: Decision("BUY", 1.0, 2.0, 20.0), 3: Decision("SELL", 1.0, 1.0, 2.0)}
    result = run_simple(frame(rows), Scripted(decisions), settings(), zero_costs())
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "END_OF_DATA"
    assert {snap["open_positions"] for snap in result.snapshots[2:-1]} == {1}


def test_short_entry_fills_and_holds():
    rows = [(100.0, 100.0, 98.0, 99.0), (99.0, 99.5, 97.0, 98.0), (98.0, 98.5, 96.0, 97.0)]
    result = run_simple(
        frame(rows), Scripted({0: Decision("SELL", 1, 2.0, 5.0)}), settings(), zero_costs()
    )
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.side == "SELL"
    assert trade.entry_price == rows[1][0]
    assert trade.exit_reason == "END_OF_DATA"


def test_too_few_bars_is_an_error():
    with pytest.raises(ValueError, match="Need more than"):
        run_simple(frame(ROWS), Scripted({}), settings(min_history=10), zero_costs())


def test_unknown_sizing_mode_is_an_error():
    with pytest.raises(ValueError, match="sizing_mode"):
        run_simple(frame(ROWS), Scripted({}), settings(sizing_mode="martingale"), zero_costs())
