"""Rule-level tests for BoomingBulls PDHL.

The point of these tests is the *rules*, not the PnL: previous-session levels,
sweep detection, EMA confirmation, next-bar entry, 1:3 target and the 50%
trailing stop. The stored-run job is covered by test_pdhl_job.py.
"""

from dataclasses import replace

import pandas as pd
import pytest

from research.backtesting.pdhl.params import PdhParams, build
from research.backtesting.pdhl.signals import day_levels, prepare
from research.backtesting.pdhl.simulate import _Bar, _trail, run
from research.backtesting.trendline.models import OpenPosition


def frame(rows: list[tuple[str, float, float, float, float]]) -> pd.DataFrame:
    data = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"])
    data["ts"] = pd.to_datetime(data["ts"], utc=True)
    for column in ("ask_open", "ask_high", "ask_low", "ask_close"):
        data[column] = data[column.replace("ask_", "")] + 0.10
    return data


def params(**overrides) -> PdhParams:
    return build(ema_period=3, ema_slope_bars=1, sl_atr_period=2, **overrides)


def test_levels_come_from_the_previous_session_only() -> None:
    # Day 1 (2026-01-01 08:00 UTC = server 10:00) high 110, low 90.
    # Day 2 must see exactly those, never its own extremes.
    rows = [
        ("2026-01-01 08:00", 100, 105, 95, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-02 08:00", 100, 120, 80, 100),
        ("2026-01-02 08:15", 100, 130, 70, 100),
    ]
    data = frame(rows)
    pdh, pdl = day_levels(data)
    assert pdh.iloc[0] != pdh.iloc[0]  # NaN on the first session
    assert pdh.iloc[2] == 110 and pdl.iloc[2] == 90
    assert pdh.iloc[3] == 110 and pdl.iloc[3] == 90


def test_sweep_requires_close_back_inside() -> None:
    # A bar that closes *above* the previous high is a breakout, not a sweep.
    rows = [
        ("2026-01-01 08:00", 100, 105, 95, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-02 08:00", 100, 105, 96, 102),
        ("2026-01-02 08:15", 102, 106, 100, 104),
        ("2026-01-02 08:30", 104, 108, 102, 103),
        ("2026-01-02 08:45", 103, 112, 101, 111),  # closes above the high
    ]
    data = prepare(frame(rows), params())
    assert data.attrs["signal_counts"]["pdh_sweeps"] == 0


def test_sweep_and_ema_turn_produce_a_short_setup() -> None:
    rows = [
        ("2026-01-01 08:00", 100, 104, 96, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-01 08:30", 100, 106, 94, 101),
        ("2026-01-02 08:00", 101, 105, 100, 104),
        ("2026-01-02 08:15", 104, 111, 103, 104),  # sweep above PDH, close back below
        ("2026-01-02 08:30", 104, 105, 100, 101),  # closes below the sweep low + EMA down
    ]
    data = prepare(frame(rows), params())
    counts = data.attrs["signal_counts"]
    assert counts["pdh_sweeps"] == 1
    signals = data[data["signal_side"] != 0]
    assert len(signals) == 1
    assert signals["signal_side"].iloc[0] == -1
    # Stop sits just above the sweep window's high (111) plus the ATR buffer.
    assert signals["signal_stop"].iloc[0] > 111


def test_confirmation_must_happen_inside_the_window() -> None:
    base = [
        ("2026-01-01 08:00", 100, 104, 96, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-01 08:30", 100, 106, 94, 101),
        ("2026-01-02 08:00", 101, 105, 100, 104),
        ("2026-01-02 08:15", 104, 111, 103, 104),  # sweep above PDH
    ]
    # Seven quiet bars, then the confirmation - one bar too late for confirm_bars=6.
    start = pd.Timestamp("2026-01-02 08:30", tz="UTC")
    quiet = [
        ((start + pd.Timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"), 104, 105, 103.5, 104)
        for i in range(7)
    ]
    late = ("2026-01-02 09:45", 104, 105, 100, 100.5)
    data = prepare(frame(base + quiet + [late]), params(confirm_bars=6))
    assert data.attrs["signal_counts"]["expired"] >= 1
    assert (data["signal_side"] != 0).sum() == 0


def test_target_is_always_three_times_the_risk() -> None:
    rows = [
        ("2026-01-01 08:00", 100, 104, 96, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-01 08:30", 100, 106, 94, 101),
        ("2026-01-02 08:00", 101, 105, 100, 104),
        ("2026-01-02 08:15", 104, 111, 103, 104),
        ("2026-01-02 08:30", 104, 105, 100, 101),
        ("2026-01-02 08:45", 101, 102, 98, 99),
        ("2026-01-02 09:00", 99, 100, 97, 98),
    ]
    result = run(frame(rows), params(use_risk=False, fixed_lot=0.01))
    assert result.trades, "expected at least one trade"
    for trade in result.trades:
        risk = abs(trade.entry_price - trade.sl_initial)
        reward = abs(trade.tp - trade.entry_price)
        assert reward == pytest.approx(3.0 * risk, rel=0.01)


def _bar(close: float, low: float | None = None, high: float | None = None):
    row = {
        "open": [close],
        "high": [high if high is not None else close + 1],
        "low": [low if low is not None else close - 1],
        "close": [close],
        "ask_open": [close + 0.1],
        "ask_high": [close + 1],
        "ask_low": [close - 1],
        "ask_close": [close + 0.1],
    }
    import numpy as np

    return _Bar(0, {key: np.array(value) for key, value in row.items()})


def test_trail_locks_half_the_profit_and_never_loosens() -> None:
    position = OpenPosition(
        side="BUY",
        entry_time="2026-01-02 08:30",
        entry_price=100.0,
        volume=0.01,
        sl=99.0,
        tp=103.0,
        atr=1.0,
        entry_bar=0,
        initial_risk=1.0,
        sl_initial=99.0,
        risk_money=1.0,
    )
    spec = params()

    _trail(position, _bar(100.2), spec)  # 0.2R profit: below the 0.5R trigger
    assert position.sl == 99.0

    _trail(position, _bar(101.0), spec)  # 1R profit -> lock 0.5R
    assert position.sl == pytest.approx(100.5)

    _trail(position, _bar(100.4), spec)  # pullback must not loosen the stop
    assert position.sl == pytest.approx(100.5)

    _trail(position, _bar(102.0), spec)  # 2R profit -> lock 1R
    assert position.sl == pytest.approx(101.0)

    _trail(position, _bar(102.5), spec)  # stop can never pass the target
    assert position.sl < position.tp


def test_trail_would_exit_a_winner_in_profit() -> None:
    # PDL sweep long: entry ~105.1, stop just under the 99.5 sweep low. Price
    # rallies to +0.87R then pulls back through the trailed stop, so the trade
    # must close positive instead of round-tripping to the original stop.
    rows = [
        ("2026-01-01 08:00", 100, 106, 100, 105),
        ("2026-01-01 08:15", 105, 110, 101, 108),
        ("2026-01-01 08:30", 108, 109, 102, 104),
        ("2026-01-02 08:00", 104, 105, 103, 104),
        ("2026-01-02 08:15", 104, 104.5, 99.5, 101),  # sweep below PDL, close back above
        ("2026-01-02 08:30", 101, 105, 101, 105),  # closes above the sweep high
        ("2026-01-02 08:45", 105, 106, 105, 105.5),  # entry bar
        ("2026-01-02 09:00", 105.5, 109, 105.5, 109),
        ("2026-01-02 09:15", 109, 110, 109, 110),
        ("2026-01-02 09:30", 110, 111, 107, 108),
    ]
    result = run(frame(rows), params(use_risk=False, fixed_lot=0.01))
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.side == "BUY"
    assert trade.exit_reason == "SL"
    assert trade.r_multiple > 0.2


def test_unknown_overrides_are_rejected() -> None:
    with pytest.raises(ValueError, match="unknown PDHL parameter"):
        build(rr=3.0, ema_lenght=20)


def test_spec_defaults_match_the_requested_rules() -> None:
    spec = PdhParams()
    assert spec.rr == 3.0
    assert spec.trail_lock == 0.5
    assert spec.rr > 1


def test_ema_trend_filter_is_respected() -> None:
    # Flat, then a sharp rise: the short confirmation must not fire against a
    # rising EMA even though price closes back below the sweep bar.
    rows = [
        ("2026-01-01 08:00", 100, 104, 96, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-01 08:30", 100, 106, 94, 101),
        ("2026-01-02 08:00", 101, 106, 101, 105),
        ("2026-01-02 08:15", 105, 111, 104, 105),
        ("2026-01-02 08:30", 105, 109, 104, 108),
    ]
    data = prepare(frame(rows), params())
    assert (data["signal_side"] != 0).sum() == 0


def test_lookback_is_pinned_to_one_session() -> None:
    with pytest.raises(ValueError, match="immediately previous session"):
        replace(PdhParams(), pdh_lookback_days=2)
