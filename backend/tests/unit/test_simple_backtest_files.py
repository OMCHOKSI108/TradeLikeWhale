import pytest

from backend.services import backtest_service
from backend.services.simple_backtest_artifacts import simple_root
from backend.services.simple_backtest_service import (
    SimpleRunNotFound,
    filtered_trades_csv,
    is_simple_run,
    simple_run_file,
)
from backend.services.strategy_service import backtest_runs
from backend.tests.unit.simple_backtest_support import RUN_ID, configure, write_run


def test_files_use_canonical_names_and_reject_others(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)
    run_id = f"simple-{RUN_ID}-mt5"

    assert simple_run_file(run_id, "trades.csv").name == "trades_EURUSD_15min_mt5.csv"
    assert simple_run_file(run_id, "equity.csv").name == "equity_curve_mt5.csv"
    assert simple_run_file(run_id, "manifest.json").name == "run_manifest.json"
    assert simple_run_file(run_id, "report.md").name == "report.md"
    with pytest.raises(SimpleRunNotFound):
        simple_run_file(run_id, "summary.json")
    with pytest.raises(SimpleRunNotFound):
        simple_run_file("simple-unknown-mt5", "report.md")


def test_filtered_trade_export_matches_detail_date_window(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    csv_text = filtered_trades_csv(f"simple-{RUN_ID}-mt5", start="2022-09-20", end="2022-09-20")

    assert csv_text.splitlines()[0].startswith("trade_id,")
    assert "T000002" in csv_text
    assert "T000001" not in csv_text


def test_backtest_service_lists_and_resolves_simple_runs(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)
    run_id = f"simple-{RUN_ID}-delta"

    assert is_simple_run(run_id)
    assert any(run["id"] == run_id for run in backtest_service.list_runs())
    assert backtest_service.run_detail(run_id)["summary"]["net_profit"] == 80.0
    assert backtest_service.run_file(run_id, "trades.csv").name == ("trades_EURUSD_15min_delta.csv")
    with pytest.raises(backtest_service.RunNotFound):
        backtest_service.run_detail("simple-unknown-mt5")


def test_strategy_service_includes_simple_runs(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    runs = backtest_runs("MomentumBreakoutV1")

    assert {run["id"] for run in runs} == {
        f"simple-{RUN_ID}-mt5",
        f"simple-{RUN_ID}-delta",
    }


def test_default_stored_run_root_is_the_strategy_tree(monkeypatch):
    monkeypatch.delenv("STRATEGIES_DIR", raising=False)
    monkeypatch.delenv("SIMPLE_BACKTEST_DIR", raising=False)

    assert simple_root().as_posix() == "strategies"
