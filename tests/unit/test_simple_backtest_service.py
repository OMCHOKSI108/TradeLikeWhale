import pytest

from backend.services.simple_backtest_service import (
    list_simple_runs,
    simple_detail,
)
from tests.unit.simple_backtest_support import RUN_ID, STRATEGY, configure, write_run


def test_lists_one_manifest_per_fee_regime(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    runs = list_simple_runs()

    assert {run["id"] for run in runs} == {
        f"simple-{RUN_ID}-mt5",
        f"simple-{RUN_ID}-delta",
    }
    assert {run["engine"] for run in runs} == {"simple"}
    assert {run["strategy"] for run in runs} == {STRATEGY}
    assert {run["files"]["trades"] for run in runs} == {
        "trades_EURUSD_15min_mt5.csv",
        "trades_EURUSD_15min_delta.csv",
    }


def test_filters_by_strategy(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    assert list_simple_runs("MomentumBreakoutV1")
    assert list_simple_runs("TrendFollowerDCA") == []


def test_detail_exposes_summary_trades_and_downsampled_equity(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    detail = simple_detail(f"simple-{RUN_ID}-mt5")

    assert detail["manifest"]["fee_regime"]["profile"] == "mt5"
    assert detail["summary"]["net_profit"] == 100.0
    assert detail["summary"]["regime"] == "mt5"
    assert len(detail["trades"]) == 2
    assert detail["trades"][0]["points"] == pytest.approx(200.0)
    assert detail["trades"][1]["points"] == pytest.approx(-100.0)
    assert detail["summary"]["captured_points"] == pytest.approx(100.0)
    assert detail["summary"]["average_points"] == pytest.approx(50.0)
    assert detail["trades"][1]["balance_after"] == pytest.approx(10086.0)
    assert [point["balance"] for point in detail["equity"]] == [10000.0, 10050.0, 10100.0]
    assert detail["extremes"]["best_trade"]["id"] == "T000001"


def test_detail_derives_points_for_legacy_trade_csvs(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path, legacy=True)

    detail = simple_detail(f"simple-{RUN_ID}-mt5")

    assert detail["trades"][0]["points"] == pytest.approx(200.0)
    assert detail["trades"][1]["points"] == pytest.approx(-100.0)
    assert detail["summary"]["captured_points"] == pytest.approx(100.0)


def test_missing_root_yields_no_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("SIMPLE_BACKTEST_DIR", str(tmp_path / "absent"))

    assert list_simple_runs() == []
