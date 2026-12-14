"""Tests for the isolated Advanced LuxAlgo monthly-reset backtester."""

import numpy as np
import pandas as pd

from backend.tests.unit.backtest_support import make_frame
from backtester.advanced.luxalgo_signals import prepare_luxalgo
from backtester.advanced.models import LuxAlgoAdvancedConfig
from backtester.advanced.monthly import settle_month
from backtester.advanced.runner import PINE_SOURCE, run_advanced
from strategies.TrendlineBreakTrendVol.python import indicators


def test_advanced_config_keeps_the_requested_monthly_risk_policy():
    config = LuxAlgoAdvancedConfig()

    assert config.strategy_id == "LUXALGO"
    assert config.initial_balance == 100.0
    assert config.max_loss_per_trade == 5.0
    assert config.monthly_reset_balance == 100.0
    assert config.broker == "delta"


def test_luxalgo_signals_match_the_pine_trendline_state_without_extra_filters():
    frame = make_frame(n=320, seed=11)
    frame["ts"] = pd.date_range("2026-01-01", periods=len(frame), freq="5min", tz="UTC")
    config = LuxAlgoAdvancedConfig()
    prepared = prepare_luxalgo(frame, config)

    high = frame["high"].to_numpy()
    low = frame["low"].to_numpy()
    close = frame["close"].to_numpy()
    atr = indicators.wilder_atr(high, low, close, config.length)
    slope = indicators.slope_series(
        close, atr, config.length, config.mult, config.calc_method.lower()
    )
    expected_buy, expected_sell, *_ = indicators.trendline_state(
        high, low, close, slope, config.length, replay_bars=None, confirm=None
    )

    np.testing.assert_array_equal(prepared["breakout_buy"].to_numpy(), expected_buy)
    np.testing.assert_array_equal(prepared["breakout_sell"].to_numpy(), expected_sell)
    np.testing.assert_array_equal(prepared["signal_buy"].to_numpy(), expected_buy)
    np.testing.assert_array_equal(prepared["signal_sell"].to_numpy(), expected_sell)


def test_advanced_stop_atr_period_is_independent_from_pine_slope_atr():
    frame = make_frame(n=320, seed=12)
    config = LuxAlgoAdvancedConfig(length=14, stop_atr_period=21)
    prepared = prepare_luxalgo(frame, config)

    expected_signal_atr = indicators.wilder_atr(
        frame["high"].to_numpy(), frame["low"].to_numpy(), frame["close"].to_numpy(), 14
    )
    expected_stop_atr = indicators.wilder_atr(
        frame["high"].to_numpy(), frame["low"].to_numpy(), frame["close"].to_numpy(), 21
    )

    np.testing.assert_array_equal(prepared["luxalgo_signal_atr"].to_numpy(), expected_signal_atr)
    np.testing.assert_array_equal(prepared["luxalgo_atr"].to_numpy(), expected_stop_atr)


def test_month_end_surplus_is_withdrawn_to_the_reset_balance():
    result = settle_month(ending_balance=250.0, reset_balance=100.0)

    assert result["profit_loss"] == 150.0
    assert result["withdrawal"] == 150.0
    assert result["deposit"] == 0.0
    assert result["next_balance"] == 100.0


def test_month_end_shortfall_is_deposited_to_the_reset_balance():
    result = settle_month(ending_balance=20.0, reset_balance=100.0)

    assert result["profit_loss"] == -80.0
    assert result["withdrawal"] == 0.0
    assert result["deposit"] == 80.0
    assert result["next_balance"] == 100.0


def test_supplied_luxalgo_source_is_preserved_with_license_header():
    source = open("research/catalog/LUXALGO.pine").read()

    assert "CC BY-NC-SA 4.0" in source
    assert 'indicator("Trendlines with Breaks [LuxAlgo]"' in source
    assert "alertcondition(upos > upos[1]" in source


def test_advanced_runner_hashes_the_bundle_pine_source():
    assert PINE_SOURCE == "strategies/Luxalgo/pinescript/luxalgo.pine"


def test_advanced_runner_writes_monthly_reset_artifacts_for_delta(tmp_path):
    frame = make_frame(n=240, seed=22)
    frame["ts"] = pd.date_range("2026-01-01", periods=len(frame), freq="12h", tz="UTC")
    data_path = tmp_path / "delta" / "XAUTUSD" / "5min.csv"
    data_path.parent.mkdir(parents=True)
    frame.to_csv(data_path, index=False)

    directory, summary = run_advanced(
        symbol="XAUTUSD",
        timeframe="5min",
        data_dir=tmp_path,
        output=tmp_path / "advanced_backtests",
    )

    assert summary["mode"] == "ADVANCED_MONTHLY_RESET"
    assert summary["initial_monthly_balance"] == 100.0
    assert summary["months"] == 4
    assert (directory / "monthly_performance.csv").is_file()
    assert (directory / "monthly_equity.csv").is_file()
    assert (directory / "run_manifest.json").is_file()
    assert (directory / "report.md").is_file()
    assert (
        tmp_path / "advanced_backtests" / "Luxalgo" / "trades" / "luxalgo_xautusd_5min_advanced.csv"
    ).is_file()
