from types import SimpleNamespace

import pandas as pd

from apps.worker.trading.evaluate import _closed_bar_start, _risk_volume
from core.strategies.live import build_strategy
from core.strategies.trendline.implementation import TrendlineStrategy


def test_build_strategy_dispatches_by_name():
    assert isinstance(build_strategy("TrendlineBreakTrendVol", {}), TrendlineStrategy)
    assert build_strategy("EnsembleBestStrategy", {}).__class__.__name__ == "EnsembleLiveStrategy"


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


def test_closed_bar_start_uses_previous_interval():
    assert _closed_bar_start(10 * 3600 + 30, "1hr") == 9 * 3600
    assert _closed_bar_start(10 * 3600 + 30, "15min") == 9 * 3600 + 45 * 60

