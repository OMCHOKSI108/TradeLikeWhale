"""Execution, sizing and determinism tests for the trendline simulator."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from research.backtesting.trendline import execution, simulate, sizing, stops
from research.backtesting.trendline.models import OpenPosition
from research.backtesting.trendline.params import TrendlineParams


def bar(open_=2000.0, high=2010.0, low=1990.0, close=2000.0, bid_off=0.0):
    return SimpleNamespace(
        bid_open=open_ - bid_off,
        bid_high=high - bid_off,
        bid_low=low - bid_off,
        bid_close=close - bid_off,
        ask_open=open_,
        ask_high=high,
        ask_low=low,
        ask_close=close,
    )


def position(side="BUY", entry=2000.0, sl=1995.0, tp=2012.5, atr=2.0, volume=1.0):
    return OpenPosition(
        side=side,
        entry_time="2024-01-01 00:00:00",
        entry_price=entry,
        volume=volume,
        sl=sl,
        tp=tp,
        atr=atr,
        entry_bar=0,
        initial_risk=abs(entry - sl),
        sl_initial=sl,
        risk_money=500.0,
    )


def test_risk_and_fixed_lot_sizing():
    params = TrendlineParams(risk_percent=1.0, contract_size=100.0)
    assert sizing.size_position(2000.0, 1995.0, 10000.0, params) == 0.2
    fixed = TrendlineParams(use_risk=False, fixed_lot=0.37)
    assert sizing.size_position(2000.0, 1995.0, 10000.0, fixed) == 0.37


def test_entry_stop_modes_and_atr_fallback():
    params = TrendlineParams(sl_mode="atr", sl_atr_mult=1.5)
    signal = {
        "atr_sl": 2.0,
        "last_ph": 2010.0,
        "last_pl": 1980.0,
        "candle_high": 2005.0,
        "candle_low": 1995.0,
    }
    assert stops.entry_stop(2000.0, "BUY", signal, params, 0.4) == 1997.0
    swing = TrendlineParams(sl_mode="swing")
    assert stops.entry_stop(2000.0, "BUY", signal, swing, 0.4) == 1980.0
    invalid = {
        "atr_sl": 2.0,
        "last_ph": 2010.0,
        "last_pl": 2005.0,
        "candle_high": 2005.0,
        "candle_low": 1995.0,
    }
    assert stops.entry_stop(2000.0, "BUY", invalid, swing, 0.4) == 1997.0


def test_stop_and_target_resolution():
    pos = position()
    assert stops.resolve_exit(pos, bar(high=2014, low=1999)) == ("TP", 2012.5)
    assert stops.resolve_exit(pos, bar(high=2011, low=1994)) == ("SL", 1995.0)
    assert stops.resolve_exit(pos, bar(open_=1990, high=1999, low=1985)) == ("SL", 1990)
    short = position(side="SELL", entry=2000.0, sl=2005.0, tp=1987.5)
    assert stops.resolve_exit(short, bar(high=2001, low=1987)) == ("TP", 1987.5)
    assert stops.resolve_exit(short, bar(high=2006, low=2001)) == ("SL", 2005.0)


def test_close_applies_slippage_and_commission():
    params = TrendlineParams(slippage_points=2.0, commission_per_lot=7.0)
    pos = position(entry=2000.0, sl=1995.0, tp=2012.5, volume=1.0)
    trade, balance = execution.close_position(
        pos, 2010.0, "2024-01-01 01:00:00", "TP", 4, 10000.0, params
    )
    assert trade.exit_price == 2009.98
    assert trade.gross_pnl == pytest.approx(998.0)
    assert trade.commission == pytest.approx(14.0)
    assert trade.net_pnl == pytest.approx(984.0)
    assert balance == pytest.approx(10984.0)


def test_breakeven_then_atr_trail_only_moves_favourably():
    params = TrendlineParams(breakeven_r=1.0, trail_start_r=1.5)
    pos = position(entry=2000.0, sl=1995.0, tp=2012.5, atr=2.0)
    stops.update_trailing(pos, bar(close=2005.6, high=2010, low=1995), params, 0.4, 2.0)
    assert pos.sl == 2000.0
    stops.update_trailing(pos, bar(close=2014.0, high=2015, low=2006), params, 0.4, 2.0)
    assert pos.sl == 2011.0
    stops.update_trailing(pos, bar(close=2008.0, high=2012, low=2005), params, 0.4, 2.0)
    assert pos.sl == 2011.0


def make_frame(n=40) -> pd.DataFrame:
    ts = pd.date_range("2024-01-01", periods=n, freq="15min", tz="UTC")
    base = np.full(n, 2000.0)
    frame = pd.DataFrame(
        {
            "ts": ts,
            "open": base,
            "high": base + 1,
            "low": base - 1,
            "close": base,
            "ask_open": base + 0.4,
            "ask_high": base + 1.4,
            "ask_low": base - 0.6,
            "ask_close": base + 0.4,
        }
    )
    frame.loc[22, ["high", "ask_high"]] = 3000.0
    return frame


def fake_prepare(frame: pd.DataFrame, params: TrendlineParams) -> pd.DataFrame:
    out = frame.copy()
    out["atr_sl"] = 1.0
    out["atr_trail"] = 1.0
    out["last_ph"] = 2100.0
    out["last_pl"] = 1900.0
    out["signal_buy"] = False
    out["signal_sell"] = False
    out.loc[20, "signal_buy"] = True
    out["warmup"] = False
    return out


def test_full_run_is_deterministic_and_costs_matter(monkeypatch):
    monkeypatch.setattr(simulate, "prepare", fake_prepare)
    frame = make_frame()
    params = TrendlineParams(slippage_points=2.0)
    first = simulate.run(frame, params)
    second = simulate.run(frame, params)
    assert len(first.trades) == 1
    assert first.trades[0].exit_reason == "TP"
    assert first.trades[0].gross_pnl > 0
    assert [(t.entry_time, t.exit_time, t.net_pnl) for t in first.trades] == [
        (t.entry_time, t.exit_time, t.net_pnl) for t in second.trades
    ]
    expensive = simulate.run(frame, TrendlineParams(slippage_points=20.0))
    assert expensive.trades[0].net_pnl < first.trades[0].net_pnl


def test_last_bar_forces_close(monkeypatch):
    monkeypatch.setattr(simulate, "prepare", fake_prepare)
    frame = make_frame(n=24)
    frame.loc[22, ["high", "ask_high"]] = 2001.0
    result = simulate.run(frame, TrendlineParams())
    assert result.trades
    assert result.trades[-1].exit_reason == "END"


def _weekend_frame(n: int = 8) -> pd.DataFrame:
    """Bars from late Friday UTC into Saturday, i.e. across the weekend zone."""
    base = np.full(n, 2000.0)
    return pd.DataFrame(
        {
            # Friday's last bars, then straight into Saturday (weekend zone).
            "ts": pd.date_range("2024-01-05 23:15", periods=n, freq="15min", tz="UTC"),
            "open": base,
            "high": base + 1,
            "low": base - 1,
            "close": base,
            "ask_open": base + 0.4,
            "ask_high": base + 1.4,
            "ask_low": base - 0.6,
            "ask_close": base + 0.4,
        }
    )


def _weekend_prepare(frame: pd.DataFrame, params: TrendlineParams) -> pd.DataFrame:
    """Flat signal frame; individual tests set the bars they need."""
    out = frame.copy()
    out["atr_sl"] = 1.0
    out["atr_trail"] = 1.0
    out["last_ph"] = 2100.0
    out["last_pl"] = 1900.0
    out["signal_buy"] = False
    out["signal_sell"] = False
    out["warmup"] = False
    return out


def test_weekend_zone_blocks_the_pending_entry(monkeypatch):
    def with_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[2, "signal_buy"] = True  # Friday 23:45 -> entry would be Saturday
        return out

    monkeypatch.setattr(simulate, "prepare", with_signal)
    frame = _weekend_frame()
    params = TrendlineParams(no_trade_weekdays=(5, 6))
    result = simulate.run(frame, params)
    assert result.trades == []
    assert result.skipped[0]["reason"] == "no-trade day"

    allowed = simulate.run(frame, TrendlineParams())
    assert allowed.trades


def test_weekend_zone_holds_an_open_position(monkeypatch):
    def early_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[0, "signal_buy"] = True  # filled on the next bar, before the zone
        return out

    monkeypatch.setattr(simulate, "prepare", early_signal)
    frame = _weekend_frame(n=6)
    result = simulate.run(frame, TrendlineParams(no_trade_weekdays=(5, 6)))
    assert result.trades
    # No flatten: the trade lives through the weekend bars and only the end
    # of the data closes it.
    assert result.trades[-1].exit_reason == "END"
    assert result.trades[-1].exit_time == "2024-01-06 00:30:00"


def test_weekend_zone_still_allows_the_stop_or_target(monkeypatch):
    def early_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[0, "signal_buy"] = True
        return out

    monkeypatch.setattr(simulate, "prepare", early_signal)
    frame = _weekend_frame(n=6)
    frame.loc[3, ["high", "ask_high"]] = 2010.0  # Saturday 00:00 spikes to TP
    result = simulate.run(frame, TrendlineParams(no_trade_weekdays=(5, 6)))
    assert result.trades[-1].exit_reason == "TP"
    assert result.trades[-1].exit_time == "2024-01-06 00:00:00"
