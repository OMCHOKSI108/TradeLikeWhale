"""Stored-run tests for BoomingBulls PDHL artefacts."""

import json
import pathlib

import pytest

from research.backtesting.pdhl.job import run_job
from research.backtesting.pdhl.params import build

DATA = pathlib.Path("data/15min_time/XAUUSD_15min.csv")
WINDOW = {"start": "2026-01-01", "end": "2026-12-08"}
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
    output = tmp_path_factory.mktemp("pdhl-runs")
    result = run_job(
        {
            "id": "pdhl-unit",
            "payload": {
                "kind": "pdhl",
                "symbol": "XAUUSD",
                "timeframe": "15min",
                **WINDOW,
                "initial_balance": 10_000.0,
            },
        },
        output_dir=output,
    )
    return output / "pdhl-unit", result


def test_writes_one_folder_per_run(stored) -> None:
    directory, _ = stored
    assert {path.name for path in directory.iterdir()} == FILES
    script = (directory / "reproduce.sh").read_text()
    assert "research.backtesting.pdhl.cli" in script
    assert "pdhl-unit" in script


def test_manifest_names_the_strategy(stored) -> None:
    directory, _ = stored
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest["engine"] == "pdhl"
    assert manifest["strategy"] == "BoomingBulls PDHL"
    assert manifest["preset"] == "pdhl"
    assert manifest["symbol"] == "XAUUSD"
    assert manifest["metrics"]["total_trades"] > 0


def test_detail_matches_the_trades(stored) -> None:
    directory, result = stored
    manifest = json.loads((directory / "manifest.json").read_text())
    detail = json.loads((directory / "detail.json").read_text())
    trades = detail["trades"]

    assert manifest["metrics"]["total_trades"] == len(trades)
    assert manifest["metrics"]["net_profit"] == pytest.approx(
        sum(trade["net_pnl"] for trade in trades), abs=0.05
    )
    assert manifest["metrics"]["net_profit"] == pytest.approx(result["metrics"]["net_profit"])
    assert len(detail["yearly"]) == 1
    assert detail["summary"]["rules"]["target"] == "3R"
    assert "50%" in detail["summary"]["rules"]["trail"]


def test_every_stored_trade_is_a_three_r_target(stored) -> None:
    directory, _ = stored
    detail = json.loads((directory / "detail.json").read_text())
    for trade in detail["trades"]:
        risk = abs(trade["entry_price"] - trade["sl_initial"])
        reward = abs(trade["tp"] - trade["entry_price"])
        assert reward == pytest.approx(3.0 * risk, rel=0.02)


def test_resolved_parameters_are_saved(stored) -> None:
    directory, _ = stored
    config = json.loads((directory / "job.json").read_text())
    assert config["params"]["rr"] == 3.0
    assert config["params"]["trail_lock"] == 0.5
    assert config["params"]["ema_period"] == 50
    assert config["params"]["symbol"] == "XAUUSD"


def test_unknown_symbol_is_rejected_before_writing(tmp_path) -> None:
    with pytest.raises(ValueError, match="no verified contract spec"):
        run_job(
            {"id": "bad", "payload": {"kind": "pdhl", "symbol": "EURUSD"}},
            output_dir=tmp_path,
        )
    assert list(tmp_path.iterdir()) == []


def test_defaults_are_the_requested_rules() -> None:
    spec = build()
    assert spec.rr == 3.0
    assert spec.trail_lock == 0.5
    assert spec.trail_trigger_r == 0.5
