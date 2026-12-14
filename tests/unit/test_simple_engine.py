"""Protective exits, end-of-data handling and sizing rejections."""

from types import SimpleNamespace

import pandas as pd

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.fills import volume_for
from backtester.simple.metrics import summarize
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
    assert trade.exit_reason == "SL"
    assert trade.exit_price == 98.0
    assert trade.bars_held == 1


def test_target_is_checked_on_the_entry_bar():
    rows = ROWS + [(100.0, 104.5, 99.5, 104.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TP"
    assert trade.exit_price == 104.0


def test_a_bar_touching_both_levels_is_a_stop():
    rows = ROWS + [(100.0, 104.5, 97.5, 100.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "SL"


def test_gap_through_the_stop_fills_at_the_open():
    rows = ROWS + [(96.0, 96.5, 95.0, 95.5)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "SL"
    assert trade.exit_price == 96.0


def test_open_position_closes_at_the_last_close():
    rows = ROWS + [(100.0, 101.0, 99.0, 100.0)]
    trade = run_simple(frame(rows), Scripted({0: BUY}), settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "END_OF_TEST"
    assert trade.exit_price == rows[-1][3]


def test_short_stop_and_target_are_mirrored():
    rows = [(100.0, 101.0, 99.0, 100.0), (100.0, 101.0, 99.0, 100.0), (100.0, 102.5, 99.5, 101.0)]
    trade = run_simple(
        frame(rows), Scripted({0: Decision("SELL", 1, 2.0, 4.0)}), settings(), zero_costs()
    ).trades[0]
    assert trade.side == "SELL"
    assert trade.exit_reason == "SL"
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


def test_account_wipeout_stops_future_entries_and_records_zero_equity():
    rows = [
        (100.0, 100.5, 99.5, 100.0),
        (100.0, 100.5, 99.5, 100.0),
        (96.0, 96.5, 95.0, 95.5),
        (95.0, 96.0, 94.0, 95.0),
    ]
    result = run_simple(
        frame(rows),
        Scripted({0: BUY, 3: BUY}),
        settings(initial_balance=1.0, lot=1.0),
        zero_costs(),
    )

    assert result.liquidated is True
    assert len(result.trades) == 1
    assert result.snapshots[-1]["balance"] == 0.0
    assert result.snapshots[-1]["equity"] == 0.0
    metrics = summarize(result, settings(initial_balance=1.0, lot=1.0))
    assert metrics["account_status"] == "LIQUIDATED"
    assert metrics["total_return_pct"] == -100.0


def test_maintenance_margin_liquidates_open_position_before_zero_equity():
    rows = [
        (100.0, 100.5, 99.5, 100.0),
        (100.0, 100.5, 99.5, 100.0),
        (99.5, 100.0, 99.0, 99.5),
        (99.0, 99.5, 98.5, 99.0),
    ]
    result = run_simple(
        frame(rows),
        Scripted({0: Decision("BUY", 10.0, 20.0, 1.0), 3: BUY}),
        settings(initial_balance=1.0, lot=1.0, maintenance_margin_rate=0.01),
        zero_costs(),
    )

    assert result.liquidated is True
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "LIQUIDATION"
    assert result.snapshots[-1]["open_positions"] == 0
    assert result.snapshots[-1]["equity"] == result.snapshots[-1]["balance"]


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


def test_max_loss_caps_risk_sizing_without_inflating_a_smaller_strategy_risk():
    delta_contract = Contract(
        size=0.001,
        point=0.5,
        lot_min=1.0,
        lot_step=1.0,
        lot_max=100_000.0,
        leverage=200.0,
    )
    configured = settings(
        contract=delta_contract,
        sizing_mode="risk_percent",
        risk_percent=3.0,
        max_loss_per_trade=5.0,
    )

    # A 100-point stop is $0.10 per contract.  The strategy's 3% risk budget
    # is therefore 30 contracts/$3, and the $5 cap must not scale it up.
    assert volume_for(configured, 100.0, 100.0, zero_costs(), entry_price=100_000.0) == 30.0


def test_max_loss_reduces_a_position_that_would_exceed_the_cap():
    delta_contract = Contract(
        size=0.001,
        point=0.5,
        lot_min=1.0,
        lot_step=1.0,
        lot_max=100_000.0,
        leverage=200.0,
    )
    configured = settings(
        contract=delta_contract,
        sizing_mode="risk_percent",
        risk_percent=10.0,
        max_loss_per_trade=5.0,
    )

    # The uncapped request would risk $10; the maximum-loss ceiling floors it
    # to 50 contracts, whose stop loss is exactly $5 before trading costs.
    assert volume_for(configured, 100.0, 100.0, zero_costs(), entry_price=100_000.0) == 50.0
