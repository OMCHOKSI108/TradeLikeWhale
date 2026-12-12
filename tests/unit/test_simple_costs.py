"""Both fee regimes must come from the validated profiles, not from constants."""

from types import SimpleNamespace

import pandas as pd
import pytest

from backtester.costs import load_cost_profile
from backtester.simple.costs import CostProfile, regimes, zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings

CONTRACT = Contract(
    size=100.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=20.0
)
PARAMS = SimpleNamespace(use_breakeven=False, use_trailing=False)


class Once:
    strategy_id = "script"
    params = PARAMS

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame.reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        return Decision("BUY", 1.0, 2.0, 50.0) if index == 0 else Decision("HOLD")


def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=3, freq="1h", tz="UTC"),
            "open": [2000.0, 2000.0, 2000.0],
            "high": [2010.0, 2010.0, 2010.0],
            "low": [1990.0, 1990.0, 1990.0],
            "close": [2000.0, 2000.0, 2000.0],
        }
    )


def settings(regime: str, **overrides) -> EngineSettings:
    values = {
        "symbol": "BTCUSD",
        "timeframe": "1hr",
        "strategy_id": "script",
        "regime": regime,
        "initial_balance": 100_000.0,
        "sizing_mode": "fixed",
        "lot": 1.0,
        "risk_percent": 1.0,
        "contract": CONTRACT,
        "min_history": 0,
    }
    values.update(overrides)
    return EngineSettings(**values)


def test_regimes_match_the_validated_profiles():
    loaded = regimes()
    assert [profile.profile for profile in loaded] == ["mt5", "delta"]
    for profile in loaded:
        values = load_cost_profile(profile.profile)
        assert profile.meta()["spread_bps"] == values["spread_bps"]
        assert profile.meta()["commission_per_lot"] == values["commission_per_lot"]


def test_fill_crosses_the_spread_adversely_on_both_sides():
    profile = CostProfile("k", "l", "p", 10.0, 0.0, 0.0, 0.0)
    assert profile.fill_price("BUY", 100.0, entering=True) > 100.0
    assert profile.fill_price("SELL", 100.0, entering=True) < 100.0
    assert profile.fill_price("BUY", 100.0, entering=False) < 100.0
    assert profile.fill_price("SELL", 100.0, entering=False) > 100.0
    assert profile.fill_price("BUY", 100.0, entering=True) == pytest.approx(100.05)


def test_spread_and_slippage_are_charged_per_unit():
    profile = CostProfile("k", "l", "p", 10.0, 5.0, 2.0, 0.0)
    assert profile.spread_cost(100.0, 2.0, 10.0) == pytest.approx(1.0)
    assert profile.slippage_cost(100.0, 2.0, 10.0) == pytest.approx(1.0)
    assert profile.commission(2.0) == pytest.approx(4.0)
    assert profile.funding(2.0, 3) == pytest.approx(0.0)


def test_delta_regime_costs_more_than_mt5_for_the_same_trades():
    mt5, delta = regimes()
    result_mt5 = run_simple(frame(), Once(), settings("mt5"), mt5)
    result_delta = run_simple(frame(), Once(), settings("delta"), delta)
    assert result_mt5.trades and result_delta.trades
    assert result_delta.trades[0].costs > result_mt5.trades[0].costs
    assert result_delta.trades[0].net_pnl < result_mt5.trades[0].net_pnl


def test_trade_arithmetic_is_auditable():
    profile = regimes()[0]
    trade = run_simple(frame(), Once(), settings("mt5"), profile).trades[0]
    assert trade.regime == "mt5"
    assert trade.costs == pytest.approx(
        trade.spread_cost + trade.slippage_cost + trade.commission + trade.funding
    )
    assert trade.net_pnl == pytest.approx(trade.gross_pnl - trade.costs)
    direction = 1.0 if trade.side == "BUY" else -1.0
    filled = (trade.exit_fill_price - trade.entry_fill_price) * direction
    assert trade.net_pnl == pytest.approx(
        filled * trade.quantity * CONTRACT.size - trade.commission - trade.funding
    )


def test_zero_costs_are_explicit_and_never_default():
    assert zero_costs().meta()["commission_per_lot"] == 0.0
    assert all(profile.profile in {"mt5", "delta"} for profile in regimes())
