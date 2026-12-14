"""A caller CSV plus a date range is a first-class simple backtest input."""

import importlib
import json
from dataclasses import replace

import pytest

from backend.tests.unit.backtest_support import make_frame
from backtester.simple.data import DataUnavailable, load_series
from backtester.simple.runner import RunRequest, run_simple
from backtester.simple.strategy_cli import main
from strategies.registry import names


@pytest.fixture()
def csv_file(tmp_path):
    path = tmp_path / "eurusd.csv"
    make_frame(n=500, seed=5).to_csv(path, index=False)
    return path


def test_explicit_csv_is_loaded_and_labelled(csv_file):
    series = load_series("EURUSD", "15min", path=csv_file)

    assert series.source == "csv"
    assert series.path == str(csv_file.resolve())
    assert series.rows == 500


def test_date_range_is_inclusive(csv_file):
    series = load_series("EURUSD", "15min", path=csv_file, start="2025-01-03", end="2025-01-14")

    assert series.start.startswith("2025-01-03T00:00:00")
    assert series.end.startswith("2025-01-14T00:00:00")
    assert 200 < series.rows < 500


def test_missing_csv_is_reported(tmp_path):
    with pytest.raises(DataUnavailable, match="CSV not found"):
        load_series("EURUSD", "15min", path=tmp_path / "absent.csv")


def test_delta_broker_prefers_delta_dataset_over_mt5_dataset(tmp_path):
    mt5 = tmp_path / "mt5" / "history_2016_2026" / "BTCUSD" / "1hr.csv"
    delta = tmp_path / "delta" / "BTCUSD" / "1hr.csv"
    mt5.parent.mkdir(parents=True)
    delta.parent.mkdir(parents=True)
    frame = make_frame(n=500, seed=5)
    mt5.write_text(frame.to_csv(index=False))
    delta.write_text(frame.to_csv(index=False))

    series = load_series("BTCUSD", "1hr", data_dir=tmp_path, broker="delta")

    assert series.source == "delta"
    assert series.path == str(delta.resolve())


def test_same_inputs_write_byte_identical_runs(csv_file, tmp_path):
    request = RunRequest(
        strategy="MomentumBreakoutV1",
        symbol="EURUSD",
        timeframe="15min",
        csv=str(csv_file),
        output=str(tmp_path / "first"),
        sizing="fixed",
        lot=0.01,
        parameters={
            "ema_fast": 8,
            "ema_slow": 21,
            "adx_threshold": 5,
            "signal_threshold": 0.1,
        },
    )
    first = run_simple(request)
    second = run_simple(replace(request, output=str(tmp_path / "second")))

    assert first.run_id == second.run_id
    assert first.blocks[0]["metrics"]["total_trades"] > 0
    assert (
        first.blocks[0]["canonical_trades_file"]
        == "MomentumBreakoutV1/trades/momentumbreakoutv1_eurusd_15min_simple_mt5.csv"
    )
    assert (
        first.blocks[1]["canonical_trades_file"]
        == "MomentumBreakoutV1/trades/momentumbreakoutv1_eurusd_15min_simple_delta.csv"
    )
    assert all(
        (request.output and (tmp_path / "first" / block["canonical_trades_file"]).is_file())
        for block in first.blocks
    )
    for path in sorted(first.directory.iterdir()):
        twin = second.directory / path.name
        assert twin.read_bytes() == path.read_bytes(), path.name


@pytest.mark.parametrize("name", names())
def test_each_bundle_exposes_a_runnable_backtest_entry(name):
    if name == "Luxalgo":
        module = importlib.import_module("strategies.Luxalgo.python.luxalgo")
        assert callable(module.Strategy)
        return
    module = importlib.import_module(f"strategies.{name}.python.backtest")

    assert module.STRATEGY_ID == name
    assert callable(module.main)


def test_list_params_prints_the_resolved_hyperparameters(capsys):
    assert main("TrendlineBreakTrendVol", ["--list-params"], symbol="XAUUSD") == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["strategy"] == "TrendlineBreakTrendVol"
    assert payload["symbol"] == "XAUUSD"
    assert payload["parameters"]["rr"] > 0
