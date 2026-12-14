from pathlib import Path

import pandas as pd

import strategies.registry as registry
from backtester.signals import prepare_frame, signal_series, warmup_bars
from backtester.simple.bundle import load_parameters
from strategies.Luxalgo.python.luxalgo import LuxalgoStrategy


def _bars() -> pd.DataFrame:
    close = [10, 11, 12, 13, 12, 11, 10, 11, 12, 13]
    return pd.DataFrame(
        {
            "ts": pd.date_range("2026-01-01", periods=len(close), freq="5min", tz="UTC"),
            "open": close,
            "high": [value + 0.5 for value in close],
            "low": [value - 0.5 for value in close],
            "close": close,
            "volume": [1] * len(close),
        }
    )


def test_luxalgo_bundle_has_draft_contract_and_pine_artifact():
    document = registry.spec("Luxalgo")

    assert document["id"] == "Luxalgo"
    assert document["status"] == "draft"
    assert document["artifacts"]["mql5"] is None
    assert (Path("strategies/Luxalgo") / document["artifacts"]["pinescript"]).is_file()
    assert document["symbols"] == ["XAUTUSD", "PAXGUSD"]
    assert document["timeframes"] == ["5min", "15min"]


def test_luxalgo_matches_pine_upper_break_on_last_closed_bar():
    decision = LuxalgoStrategy({"length": 3}).decide(_bars())

    assert decision["action"] == "BUY"
    assert decision["bar_time"] == int(_bars().iloc[-2]["ts"].timestamp())


def test_luxalgo_ignores_the_incomplete_last_bar():
    bars = _bars()
    bars.loc[bars.index[-1], ["high", "low", "close"]] = [100, 99, 100]

    decision = LuxalgoStrategy({"length": 3}).decide(bars)

    assert decision["action"] == "BUY"


def test_luxalgo_exposes_the_canonical_backtest_prepare_and_signal_surface():
    frame = pd.concat([_bars()] * 32, ignore_index=True)
    frame["ts"] = pd.date_range("2026-01-01", periods=len(frame), freq="5min", tz="UTC")
    parameters = {"length": 14, "mult": 1.0, "slope_method": "atr", "backpaint": True}

    prepared = prepare_frame(frame, parameters, "Luxalgo")
    actions = signal_series(prepared, parameters, "Luxalgo")

    assert len(actions) == len(frame)
    assert warmup_bars(parameters, "Luxalgo") == 28
    assert {"atr", "luxalgo_upper_break", "luxalgo_lower_break"} <= set(prepared.columns)
    assert all(action in {"BUY", "SELL", "HOLD"} for action in actions)


def test_luxalgo_parameter_resolution_records_the_requested_timeframe():
    parameters = load_parameters("Luxalgo", "XAUTUSD", timeframe="15min")

    assert parameters["timeframe"] == "15min"
    assert parameters["length"] == 14
