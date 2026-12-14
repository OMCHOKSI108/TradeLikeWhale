"""Stored-run job: every artefact must come from the simulation itself."""

import json
import pathlib

import pytest

from strategies.TrendlineBreakTrendVol.python.job import run_job, safe_run_id
from strategies.TrendlineBreakTrendVol.python.specs import SYMBOL_SPECS, spec_for

DATA = pathlib.Path("data/15min_time/XAUUSD_15min.csv")
WINDOW = {"start": "2026-10-01", "end": "2026-11-01"}
FILES = {
    "manifest.json",
    "summary.json",
    "detail.json",
    "trades.csv",
    "equity.csv",
    "job.json",
    "reproduce.sh",
}

pytestmark = pytest.mark.skipif(not DATA.exists(), reason="trendline data not present")


@pytest.fixture(scope="module")
def stored(tmp_path_factory: pytest.TempPathFactory) -> tuple[pathlib.Path, dict]:
    output = tmp_path_factory.mktemp("runs")
    result = run_job(
        {
            "id": "unit-run",
            "payload": {
                "kind": "trendline",
                "preset": "trend_vol",
                "symbol": "XAUUSD",
                "timeframe": "15min",
                **WINDOW,
                "initial_balance": 10_000.0,
            },
        },
        output_dir=output,
    )
    return output / "unit-run", result


def test_writes_one_folder_per_run(stored) -> None:
    directory, _ = stored
    assert {path.name for path in directory.iterdir()} == FILES
    script = (directory / "reproduce.sh").read_text()
    assert "strategies.TrendlineBreakTrendVol.python.cli" in script
    assert "--preset trend_vol" in script
    assert "unit-run" in script


def test_manifest_metrics_match_the_trades(stored) -> None:
    directory, result = stored
    manifest = json.loads((directory / "manifest.json").read_text())
    detail = json.loads((directory / "detail.json").read_text())
    trades = detail["trades"]

    assert manifest["metrics"]["total_trades"] == len(trades)
    assert manifest["metrics"]["net_profit"] == pytest.approx(
        sum(trade["net_pnl"] for trade in trades), abs=0.05
    )
    assert manifest["metrics"]["net_profit"] == pytest.approx(result["metrics"]["net_profit"])
    assert manifest["window"]["rows"] == detail["summary"]["rows"]
    assert detail["summary"]["data_start"] >= WINDOW["start"]


def test_equity_and_buckets_are_consistent(stored) -> None:
    directory, _ = stored
    detail = json.loads((directory / "detail.json").read_text())
    summary = detail["summary"]
    equity = detail["equity"]

    assert equity[0]["balance"] == pytest.approx(summary["initial_balance"], abs=0.01)
    assert equity[-1]["balance"] == pytest.approx(summary["final_balance"], abs=1.0)
    assert len(detail["yearly"]) >= 1
    if detail["trades"]:
        days = {trade["exit_time"][:10] for trade in detail["trades"]}
        assert {row["key"] for row in detail["daily"]} == days
    monthly_trades = sum(row["trades"] for row in summary["monthly"])
    assert monthly_trades == summary["total_trades"]
    # Numpy scalars must have been normalised away for json.dumps(allow_nan=False).
    assert all(isinstance(row["wins"], int) for row in detail["daily"])


def test_unknown_symbol_is_rejected(tmp_path) -> None:
    with pytest.raises(ValueError, match="no verified contract spec"):
        run_job(
            {"id": "x", "payload": {"kind": "trendline", "symbol": "EURUSD"}},
            output_dir=tmp_path,
        )
    assert list(tmp_path.iterdir()) == []


def test_run_ids_cannot_escape_the_root() -> None:
    assert "/" not in safe_run_id("../../etc/passwd")
    assert ".." not in safe_run_id("..")
    assert safe_run_id("") == "run"


def test_specs_ignore_the_broker_suffix() -> None:
    assert spec_for("BTCUSD#") == SYMBOL_SPECS["BTCUSD"]
    assert spec_for("XAUUSD")["ask_source"] == "feed"
    assert spec_for("BTCUSD")["ask_source"] == "synthetic"
