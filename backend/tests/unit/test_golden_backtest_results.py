"""Golden compatibility checks for each retained backtest engine family."""

import json
from pathlib import Path

import pytest

from backend.tests.artifacts import missing_artifacts, requires_artifacts

GOLDEN = json.loads(Path("backend/tests/fixtures/v2_golden_results.json").read_text())


def test_stored_golden_results_are_present_and_unchanged():
    missing = missing_artifacts([item["path"] for item in GOLDEN["stored"]])
    if missing:
        pytest.skip("untracked report artifacts missing: " + ", ".join(missing))
    for item in GOLDEN["stored"]:
        report = json.loads(Path(item["path"]).read_text())
        for key, expected in item["expected"].items():
            assert report[key] == expected, f"golden mismatch: {item['engine']}:{key}"


def test_golden_fixture_covers_each_engine_family():
    assert {item["engine"] for item in GOLDEN["stored"]} == {
        "trendline",
        "pdhl",
        "portfolio",
    }
    assert {item["engine"] for item in GOLDEN["generated"]} == {
        "ensemble",
        "workflow",
        "ma_atr",
    }


@requires_artifacts(
    "data/15min_time/EURUSD_15min.csv",
    "data/1hr_time/BTCUSD#_1hr.csv",
)
def test_generated_golden_results_match_current_engine_outputs(tmp_path, monkeypatch):
    from backend.worker.research.jobs import execute

    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    monkeypatch.setenv("DATA_DIR", str(Path("data").resolve()))
    for item in GOLDEN["generated"]:
        payload = {
            "kind": "backtest"
            if item["engine"] == "ensemble"
            else ("strategy_backtest" if item["engine"] == "workflow" else item["engine"]),
            "symbol": item["symbol"],
            "timeframe": item["timeframe"],
            "candles": item["candles"],
            "parameters": {},
            "trials": 1,
            "monte_carlo_runs": 10,
            "seed": item["seed"],
        }
        if item["engine"] == "workflow":
            payload.update(
                {
                    "strategy": "EnsembleBestStrategy",
                    "initial_balance": 10000,
                    "sizing_mode": "fixed",
                    "lot": 0.01,
                    "risk_percent": 1.0,
                    "slippage_bps": 1.0,
                    "delay_bars": 1,
                    "sl_atr": 1.5,
                    "tp_atr": 2.0,
                    "max_positions": 5,
                }
            )
        result = execute({"id": f"golden-{item['engine']}", "payload": payload})
        report = json.loads((tmp_path / result["report"]).read_text())
        values = (
            report["stats"]
            if item["engine"] == "ensemble"
            else (
                report["metrics"]
                if item["engine"] == "workflow"
                else report["in_sample"]["performance"]["core"]
            )
        )
        if item["engine"] == "ma_atr":
            values = {**values, "final_equity": report["in_sample"]["equity"][-1]["equity"]}
        for key, expected in item["expected"].items():
            assert values[key] == expected, f"golden mismatch: {item['engine']}:{key}"
