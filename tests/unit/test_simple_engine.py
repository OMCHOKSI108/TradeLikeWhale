"""Protective exits, end-of-data handling and sizing rejections."""

from types import SimpleNamespace

import pandas as pd

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings

CONTRACT = Contract(
    size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)
PARAMS = SimpleNamespace(use_breakeven=False, use_trailing=False)


class Scripted:
    strategy_id = "script"
    params = PARAMS

    def __init__(self, decisions: dict[int, Decision]) -> None:
        self.decisions = decisions

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame.reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        return self.decisions.get(index, Decision("HOLD"))


def frame(rows):
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=len(rows), freq="1h", tz="UTC"),
            "open": [r[0] for r in rows],
            "high": [r[1] for r in rows],
            "low": [r[2] for r in rows],
            "close": [r[3] for r in rows],
        }
    )


def settings(**overrides):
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


BUY = Decision("BUY", 1.0, 2.0, 4.0)
ROWS = [(100.0, 101.0, 99.0, 100.0), (100.0, 101.0, 99.0, 100.0)]


def test_stop_is_checked_on_the_entry_bar():
    rows = ROWS + [(100.0, 100.5, 97.5, 98.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.entry_price == 100.0
    assert trade.exit_reason == "STOP"
    assert trade.exit_price == 98.0
    assert trade.bars_held == 1


def test_target_is_checked_on_the_entry_bar():
    rows = ROWS + [(100.0, 104.5, 99.5, 104.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TARGET"
    assert trade.exit_price == 104.0


def test_a_bar_touching_both_levels_is_a_stop():
    rows = ROWS + [(100.0, 104.5, 97.5, 100.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "STOP"


def test_gap_through_the_stop_fills_at_the_open():
    rows = ROWS + [(96.0, 96.5, 95.0, 95.5)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "STOP"
    assert trade.exit_price == 96.0


def test_open_position_closes_at_the_last_close():
    rows = ROWS + [(100.0, 101.0, 99.0, 100.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "END_OF_DATA"
    assert trade.exit_price == rows[-1][3]


def test_short_stop_and_target_are_mirrored():
    rows = [(100.0, 101.0, 99.0, 100.0), (100.0, 101.0, 99.0, 100.0), (100.0, 102.5, 99.5, 101.0)]
    trade = run_simple(
        frame(rows), Scripted({0: Decision("SELL", 1, 2.0, 4.0)}), settings(), zero_costs()
    ).trades[0]
    assert trade.side == "SELL"
    assert trade.exit_reason == "STOP"
    assert trade.exit_price == 102.0


def test_volume_below_the_lot_minimum_is_rejected():
    result = run_simple(
        frame(ROWS), Scripted({0: BUY}), settings(lot=0.001, sizing_mode="fixed"), zero_costs()
    )
    assert result.trades == []
    assert result.rejections[0]["reason"] == "volume_below_minimum"


def test_insufficient_margin_is_rejected():
    contract = Contract(
        size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=0.01
    )
    result = run_simple(
        frame(ROWS), Scripted({0: BUY}), settings(contract=contract, lot=10.0), zero_costs()
    )
    assert result.trades == []
    assert result.rejections[0]["reason"] == "insufficient_margin"


def test_risk_sizing_uses_the_signal_stop_distance():
    contract = Contract(
        size=100_000.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
    )
    result = run_simple(
        frame(ROWS),
        Scripted({0: BUY}),
        settings(contract=contract, sizing_mode="risk_percent", risk_percent=1.0, lot=0.01),
        zero_costs(),
    )
    assert result.trades == []
    assert result.rejections[0]["reason"] == "volume_below_minimum"
