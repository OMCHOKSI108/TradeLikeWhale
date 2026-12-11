from pathlib import Path

import pandas as pd
import pytest

import backtester.signals as canonical_signals
from research.backtesting.workflow.signals import (
    prepare_frame,
    signal_series,
    warmup_bars,
)
from strategies.EnsembleBestStrategy.python.strategy_v1 import EnsembleStrategy
from tests.unit.backtest_support import PARAMS, make_frame

INDICATORS = [
    "ema_fast_opt",
    "ema_slow_opt",
    "rsi_opt",
    "macd_opt",
    "macd_signal_opt",
    "bb_upper_opt",
    "bb_lower_opt",
    "adx",
    "stoch_k",
    "momentum",
    "volume_ratio",
    "atr",
]


def test_only_closed_history_changes_indicator_values():
    frame = make_frame()
    full = prepare_frame(frame, PARAMS)
    cutoff = 300
    prefix = prepare_frame(frame.iloc[: cutoff + 1].copy(), PARAMS)
    for column in INDICATORS:
        assert prefix.loc[cutoff, column] == pytest.approx(
            full.loc[cutoff, column], rel=1e-12, abs=1e-12
        )


def test_future_bars_do_not_change_past_signals():
    frame = make_frame()
    full_signals = signal_series(prepare_frame(frame, PARAMS), PARAMS)
    cutoff = 300
    past_signals = signal_series(prepare_frame(frame.iloc[: cutoff + 1].copy(), PARAMS), PARAMS)
    assert past_signals == full_signals[: cutoff + 1]


def test_warmup_bars_are_hold_and_actions_are_known():
    frame = make_frame()
    prepared = prepare_frame(frame, PARAMS)
    actions = signal_series(prepared, PARAMS)
    warmup = warmup_bars(PARAMS)
    assert set(actions) <= {"BUY", "SELL", "HOLD"}
    assert all(action == "HOLD" for action in actions[:warmup])
    assert any(action != "HOLD" for action in actions[warmup:])


def test_signal_series_matches_the_live_ensemble_contract():
    frame = make_frame()
    prepared = prepare_frame(frame, PARAMS)
    actions = signal_series(prepared, PARAMS)
    strategy = EnsembleStrategy(config=PARAMS)
    warmup = warmup_bars(PARAMS)
    for index in range(warmup, len(prepared)):
        action, _ = strategy.generate_signal(prepared.iloc[index])
        expected = action if action in {"BUY", "SELL"} else "HOLD"
        assert actions[index] == expected


def test_prepare_requires_ohlcv_and_preserves_utc():
    frame = make_frame(60)
    prepared = prepare_frame(frame, PARAMS)
    assert isinstance(prepared["ts"].dtype, pd.DatetimeTZDtype)
    with pytest.raises(ValueError, match="missing columns"):
        prepare_frame(frame.drop(columns=["volume"]), PARAMS)


def test_signal_helpers_are_owned_by_backtester_boundary():
    assert prepare_frame.__module__ == "backtester.signals"


def test_trendline_backtest_uses_the_registry_runtime_for_closed_bars(monkeypatch):
    calls = []

    class Runtime:
        def decide(self, bars):
            calls.append(len(bars))
            return {"action": "BUY" if len(bars) >= 3 else "HOLD"}

    monkeypatch.setattr(canonical_signals, "build_strategy", lambda _name, _params: Runtime())
    prepared = canonical_signals.prepare_frame(make_frame(8), {}, "TrendlineBreakTrendVol")
    actions = canonical_signals.signal_series(prepared, {}, "TrendlineBreakTrendVol")

    assert actions[0] == "HOLD"
    assert actions[-2] == "BUY"
    assert actions[-1] == "HOLD"
    assert calls == list(range(2, 9))


def test_backtester_uses_registered_strategy_runtime_boundary():
    source = Path("backtester/signals.py").read_text()
    assert "from strategies.runtime import" in source
    legacy_import = "from " + ".".join(("core", "strategies", "ensemble", "implementation"))
    assert legacy_import not in source
