"""Tests for price-unit points (-20 for 4520->4500) and TSL exit reasons."""

from types import SimpleNamespace

import pandas as pd
import pytest

from backtester.advanced.engine import simulate_month
from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings
from strategies.TrendlineBreakTrendVol.python import execution, models, stops
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams

XAU_CONTRACT = Contract(
    size=100.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)


class _Scripted:
    strategy_id = "script"

    def __init__(self, decisions: dict[int, Decision], params: object = None) -> None:
        self.decisions = decisions
        self.params = params

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame.reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        return self.decisions.get(index, Decision("HOLD"))


def _frame(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=len(rows), freq="1h", tz="UTC"),
            "open": [r[0] for r in rows],
            "high": [r[1] for r in rows],
            "low": [r[2] for r in rows],
            "close": [r[3] for r in rows],
        }
    )


def _settings(strategy_id: str = "script") -> EngineSettings:
    return EngineSettings(
        symbol="XAUUSD",
        timeframe="15min",
        strategy_id=strategy_id,
        regime="zero",
        initial_balance=10_000.0,
        sizing_mode="fixed",
        lot=0.01,
        risk_percent=1.0,
        contract=XAU_CONTRACT,
        min_history=0,
    )


def test_xauusd_buy_4520_exit_4500_records_minus_20_points_in_simple_and_advanced():
    rows = [
        (4520.0, 4522.0, 4518.0, 4520.0),
        (4520.0, 4521.0, 4499.0, 4500.0),
        (4500.0, 4501.0, 4499.0, 4500.0),
    ]
    frame = _frame(rows)
    decider = _Scripted({0: Decision("BUY", 10.0, 20.0, 40.0)})

    simple_trade = run_simple(frame, decider, _settings(), zero_costs()).trades[0]
    month_res, adv_trades, _ = simulate_month(
        frame,
        [0, 1, 2],
        decider=decider,
        month="2025-01",
        settings=_settings(),
        costs=zero_costs(),
        trade_number_start=1,
    )

    assert simple_trade.entry_fill_price == 4520.0
    assert simple_trade.exit_fill_price == 4500.0
    assert simple_trade.points == pytest.approx(-20.0)
    assert adv_trades[0].points == pytest.approx(-20.0)
    assert month_res.points == pytest.approx(-20.0)


def test_trendline_execution_records_price_points_not_divided_by_point_size():
    params = TrendlineParams(slippage_points=0.0, commission_per_lot=0.0, point=0.01)
    pos = models.OpenPosition(
        side="BUY",
        entry_time="2025-01-01 00:00:00",
        entry_price=4520.0,
        volume=0.01,
        sl=4500.0,
        tp=4560.0,
        atr=10.0,
        entry_bar=0,
        initial_risk=20.0,
        sl_initial=4500.0,
        risk_money=20.0,
    )
    trade, _ = execution.close_position(pos, 4500.0, "2025-01-01 01:00:00", "SL", 1, 1000.0, params)
    assert trade.points == pytest.approx(-20.0)


def test_advanced_records_tsl_exit_reason_when_trailing_stop_exits():
    rows = [
        (4500.0, 4502.0, 4498.0, 4500.0),
        (4500.0, 4530.0, 4499.0, 4525.0),
        (4515.0, 4516.0, 4510.0, 4512.0),
    ]
    trailing = SimpleNamespace(
        use_breakeven=False,
        use_trailing=True,
        trail_start_r=0.5,
        trail_atr_mult=1.0,
        trail_step_points=1.0,
    )
    decider = _Scripted(
        {0: Decision("BUY", 10.0, 10.0, 100.0), 1: Decision("HOLD", 10.0)}, trailing
    )
    _, adv_trades, _ = simulate_month(
        _frame(rows),
        [0, 1, 2],
        decider=decider,
        month="2025-01",
        settings=_settings(),
        costs=zero_costs(),
        trade_number_start=1,
    )
    assert adv_trades[0].exit_reason == "TSL"


def test_trendline_stops_record_tsl_when_trailing_moves_sl():
    params = TrendlineParams(
        use_breakeven=False, use_trailing=True, trail_start_r=1.0, trail_atr_mult=1.0
    )
    pos = models.OpenPosition(
        side="BUY",
        entry_time="t0",
        entry_price=4500.0,
        volume=0.01,
        sl=4490.0,
        tp=4550.0,
        atr=10.0,
        entry_bar=0,
        initial_risk=10.0,
        sl_initial=4490.0,
        risk_money=10.0,
    )
    bar_up = SimpleNamespace(
        bid_close=4525.0, ask_close=4525.2, bid_open=4500.0, bid_low=4499.0, bid_high=4526.0
    )
    stops.update_trailing(pos, bar_up, params, 0.2, 10.0)
    assert pos.stop_reason == "TSL"

    bar_hit = SimpleNamespace(bid_open=4510.0, bid_low=4508.0, bid_high=4516.0)
    exit_hit = stops.resolve_exit(pos, bar_hit)
    assert exit_hit is not None
    assert exit_hit[0] == "TSL"


def test_ensemble_decider_supports_trailing_stop_exit_reason():
    from backtester.simple.strategies import EnsembleDecider

    decider = EnsembleDecider(
        "Luxalgo",
        {"length": 3, "use_trailing": True, "trail_start_r": 0.5, "trail_atr_mult": 0.5},
    )
    assert decider.params is not None and decider.params.use_trailing is True
    rows = [
        (4500.0, 4502.0, 4498.0, 4500.0),
        (4500.0, 4530.0, 4499.0, 4525.0),
        (4515.0, 4516.0, 4505.0, 4510.0),
    ]
    frame = _frame(rows)
    frame["atr"] = [10.0, 10.0, 10.0]
    scripted = _Scripted({0: Decision("BUY", 10.0, 10.0, 100.0)}, decider.params)
    trade = run_simple(frame, scripted, _settings(), zero_costs()).trades[0]
    assert trade.exit_reason == "TSL"
