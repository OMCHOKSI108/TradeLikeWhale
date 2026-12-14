from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from backend.worker.trading.evaluate import _closed_bar_start, _risk_volume
from strategies.runtime import build_strategy
from strategies.TrendlineBreakTrendVol.python.strategy_v1 import TrendlineStrategy


def test_worker_uses_canonical_strategy_runtime_boundary():
    source = Path("backend/worker/trading/evaluate.py").read_text()
    assert "from strategies.runtime import build_strategy" in source
    assert "from core.strategies.live import build_strategy" not in source


def test_legacy_live_facade_is_removed():
    assert not Path("core/strategies/live.py").exists()


def test_build_strategy_dispatches_by_name():
    assert isinstance(build_strategy("TrendlineBreakTrendVol", {}), TrendlineStrategy)
    ensemble = build_strategy("EnsembleBestStrategy", {})
    assert ensemble.__class__.__name__ == "EnsembleLiveStrategy"
    assert ensemble.__class__.__module__ == "strategies.EnsembleBestStrategy.python.strategy_v1"


def test_registered_runtime_implementation_lives_inside_its_bundle():
    trendline = build_strategy("TrendlineBreakTrendVol", {})
    ensemble = build_strategy("EnsembleBestStrategy", {})

    assert trendline.__class__.__module__ == (
        "strategies.TrendlineBreakTrendVol.python.strategy_v1"
    )
    assert ensemble.__class__.__module__ == "strategies.EnsembleBestStrategy.python.strategy_v1"


def test_trendline_bundle_owns_signal_dependencies():
    source = Path("strategies/TrendlineBreakTrendVol/python/strategy_v1.py").read_text()

    legacy_namespace = ".".join(("research", "backtesting", "trendline"))
    assert legacy_namespace not in source


def test_all_day_one_strategies_can_start_in_paper_mode():
    frame = pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=10, freq="h", tz="UTC"),
            "open": 1.0,
            "high": 1.0,
            "low": 1.0,
            "close": 1.0,
            "volume": 1.0,
        }
    )
    names = [
        "TrendlineBreakTrendVol",
        "EnsembleBestStrategy",
        "OptimizedUSDBest",
        "TrendFollowerDCA",
        "MomentumBreakoutV1",
        "ScalpingProV2",
    ]

    for name in names:
        assert build_strategy(name, {}).decide(frame)["action"] == "HOLD"


def test_build_strategy_fails_closed_for_unknown_named_strategy():
    with pytest.raises(ValueError, match="Unknown strategy"):
        build_strategy("does-not-exist", {})


def test_build_strategy_preserves_legacy_none_fallback():
    assert build_strategy(None, {}).__class__.__name__ == "EnsembleLiveStrategy"


def test_build_strategy_preserves_the_persisted_technical_ensemble_alias():
    assert build_strategy("Technical_Ensemble", {}).__class__.__name__ == "EnsembleLiveStrategy"


def test_trendline_adapter_holds_without_enough_history():
    frame = pd.DataFrame(
        {
            "ts": pd.date_range("2026-01-01", periods=10, freq="h", tz="UTC"),
            "open": 1.0,
            "high": 1.0,
            "low": 1.0,
            "close": 1.0,
            "volume": 1.0,
        }
    )
    decision = TrendlineStrategy({"rr": 3.0}).decide(frame)
    assert decision["action"] == "HOLD"
    assert decision["params"].rr == 3.0


def test_trendline_parameters_from_document_are_typed():
    params = TrendlineStrategy(
        {"rr": 5.0, "no_trade_weekdays": [5, 6], "preset": "trend_vol", "unknown": 1}
    ).params
    assert params.no_trade_weekdays == (5, 6)
    assert params.rr == 5.0


def test_risk_sizing_rounds_to_step_and_refuses_below_minimum():
    runtime = SimpleNamespace(broker=SimpleNamespace(account=lambda: {"equity": 10000}))
    params = SimpleNamespace(risk_percent=1.0)
    metadata = {
        "contract_size": 100,
        "volume_step": 0.01,
        "volume_min": 0.01,
        "volume_max": 100,
    }
    assert _risk_volume(runtime, {"params": params, "sl_distance": 5.0}, metadata) == 0.2
    assert _risk_volume(runtime, {"params": params, "sl_distance": 100000}, metadata) is None


def test_live_risk_sizing_treats_max_loss_as_a_ceiling():
    runtime = SimpleNamespace(broker=SimpleNamespace(account=lambda: {"equity": 100}))
    metadata = {
        "contract_size": 0.001,
        "volume_step": 1,
        "volume_min": 1,
        "volume_max": 100_000,
    }
    params = SimpleNamespace(risk_percent=10.0, max_loss_per_trade=5.0)

    assert _risk_volume(runtime, {"params": params, "sl_distance": 100}, metadata) == 50


def test_closed_bar_start_uses_previous_interval():
    assert _closed_bar_start(10 * 3600 + 30, "1hr") == 9 * 3600
    assert _closed_bar_start(10 * 3600 + 30, "15min") == 9 * 3600 + 45 * 60
