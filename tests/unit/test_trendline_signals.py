"""Causality and replay-parity tests for the trendline signal port."""

import numpy as np
import pandas as pd

from strategies.TrendlineBreakTrendVol.python import indicators as ta
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.signals import prepare


def make_frame(n: int = 800, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 2000.0 + np.cumsum(rng.normal(0.02, 1.2, n))
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + rng.uniform(0.1, 1.0, n)
    low = np.minimum(open_, close) - rng.uniform(0.1, 1.0, n)
    spread = 0.4
    ts = pd.date_range("2024-01-01", periods=n, freq="15min", tz="UTC")
    return pd.DataFrame(
        {
            "ts": ts,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": 1.0,
            "ask_open": open_ + spread,
            "ask_high": high + spread,
            "ask_low": low + spread,
            "ask_close": close + spread,
        }
    )


def test_atr_matches_manual_wilder_rma():
    high = np.array([10.0, 11, 12, 13, 14, 15])
    low = np.array([9.0, 9.5, 10.5, 11, 12, 13])
    close = np.array([9.5, 10.5, 11.5, 12, 13, 14])
    atr = ta.wilder_atr(high, low, close, 3)
    tr = [1.0, 1.5, 1.5, 2.0, 2.0, 2.0]
    expected = np.mean(tr[:3])
    assert atr[2] == expected
    for i in range(3, len(high)):
        expected = (expected * 2 + tr[i]) / 3
        assert atr[i] == expected


def test_pivot_high_is_confirmed_only_after_length_bars():
    high = np.array([1.0, 2, 3, 4, 5, 4, 3, 2, 1, 0, 0, 0], dtype=float)
    low = high - 1
    is_high, _ = ta.pivot_flags(high, low, length=2)
    # Candidate bar 4 (value 5); needs two bars on each side.
    assert not is_high[4]
    assert not is_high[5]
    assert is_high[6]
    assert not is_high[3]


def test_signals_do_not_change_when_future_bars_change():
    frame = make_frame()
    params = TrendlineParams()
    base = prepare(frame, params)
    changed = frame.copy()
    changed.loc[700:, ["open", "high", "low", "close"]] *= 1.15
    changed.loc[700:, ["ask_open", "ask_high", "ask_low", "ask_close"]] *= 1.15
    after = prepare(changed, params)
    cutoff = 700
    for column in ("breakout_buy", "breakout_sell", "signal_buy", "signal_sell"):
        assert np.array_equal(base[column].to_numpy()[:cutoff], after[column].to_numpy()[:cutoff])
    assert np.array_equal(base["last_ph"].to_numpy()[:cutoff], after["last_ph"].to_numpy()[:cutoff])


def test_windowed_state_matches_slice_replay():
    frame = make_frame()
    params = TrendlineParams(replay_bars=150)
    high, low, close = (frame[c].to_numpy() for c in ("high", "low", "close"))
    atr = ta.wilder_atr(high, low, close, params.length)
    slope = ta.slope_series(close, atr, params.length, params.slope_mult, params.slope_method)
    full = ta.trendline_state(high, low, close, slope, params.length, params.replay_bars)
    for i in range(400, 430):
        window = slice(i - params.replay_bars + 1, i + 1)
        part = ta.trendline_state(
            high[window],
            low[window],
            close[window],
            slope[window],
            params.length,
            params.replay_bars,
        )
        assert part[0][-1] == full[0][i]
        assert part[1][-1] == full[1][i]
        assert part[2][-1] == full[2][i]


def test_chop_and_confirmation_filters_are_causal_and_reduce_signals():
    frame = make_frame(1200, seed=11)
    plain = prepare(frame, TrendlineParams(trend_filter="off"))
    chopped = prepare(
        frame,
        TrendlineParams(trend_filter="off", chop_filter=True, adx_min=20.0),
    )
    # Every filtered signal must also exist in the unfiltered set.
    assert not (chopped.signal_buy & ~plain.signal_buy).any()
    assert not (chopped.signal_sell & ~plain.signal_sell).any()
    assert chopped.signal_buy.sum() <= plain.signal_buy.sum()

    confirmed = prepare(
        frame,
        TrendlineParams(trend_filter="off", min_range_atr=1.0, volume_mult=1.1),
    )
    assert not (confirmed.signal_buy & ~plain.signal_buy).any()
    assert confirmed.signal_buy.sum() <= plain.signal_buy.sum()

    # Causality: truncating the future cannot change a past signal.
    cut = prepare(frame.iloc[:900].copy(), TrendlineParams(trend_filter="off"))
    assert np.array_equal(cut.signal_buy.to_numpy(), plain.signal_buy.to_numpy()[:900])
