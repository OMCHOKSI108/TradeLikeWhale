import pytest

from backend.services.simple_backtest_service import (
    list_simple_runs,
    simple_detail,
)
from backend.tests.unit.simple_backtest_support import RUN_ID, STRATEGY, configure, write_run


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


def test_filters_stored_runs_by_symbol_timeframe_engine_and_date(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    filtered = list_simple_runs(
        symbol="EURUSD",
        timeframe="15min",
        engine="mt5",
        start="2022-01-01",
        end="2023-01-01",
    )

    assert len(filtered) == 1
    assert filtered[0]["symbol"] == "EURUSD"
    assert filtered[0]["fee_regime"]["profile"] == "mt5"
    assert list_simple_runs(engine="delta")[0]["fee_regime"]["profile"] == "delta"
    assert list_simple_runs(symbol="BTCUSD") == []


def test_detail_exposes_summary_trades_and_downsampled_equity(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    detail = simple_detail(f"simple-{RUN_ID}-mt5")

    assert detail["manifest"]["fee_regime"]["profile"] == "mt5"
    assert detail["summary"]["net_profit"] == 100.0
    assert detail["summary"]["regime"] == "mt5"
    assert len(detail["trades"]) == 2
    assert detail["trades"][0]["points"] == pytest.approx(0.0196)
    assert detail["trades"][1]["points"] == pytest.approx(-0.0104)
    assert detail["summary"]["captured_points"] == pytest.approx(0.0092)
    assert detail["summary"]["average_points"] == pytest.approx(0.0046)
    assert detail["summary"]["gst"] == pytest.approx(0.0)
    assert detail["summary"]["account_status"] == "COMPLETED"
    assert detail["trades"][1]["balance_after"] == pytest.approx(10086.0)
    assert [point["balance"] for point in detail["equity"]] == [10000.0, 10050.0, 10100.0]
    assert detail["extremes"]["best_trade"]["id"] == "T000001"
    assert detail["daily"] == [
        {
            "key": "2022-09-19",
            "net_pnl": 193.0,
            "trades": 1,
            "wins": 1,
            "losses": 0,
            "win_rate": 100.0,
            "avg_pnl": 193.0,
        },
        {
            "key": "2022-09-20",
            "net_pnl": -107.0,
            "trades": 1,
            "wins": 0,
            "losses": 1,
            "win_rate": 0.0,
            "avg_pnl": -107.0,
        },
    ]
    assert detail["summary"]["monthly"] == [
        {
            "month": "2022-09",
            "start_balance": 10000.0,
            "end_balance": 10086.0,
            "return_pct": 0.86,
            "net_pnl": 86.0,
            "trades": 2,
            "wins": 1,
            "losses": 1,
            "win_rate": 50.0,
            "profit_factor": 1.80373832,
            "average_profit": 193.0,
            "average_loss": -107.0,
        }
    ]


def test_detail_derives_execution_points_for_legacy_trade_csvs(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path, legacy=True)

    detail = simple_detail(f"simple-{RUN_ID}-mt5")

    assert detail["trades"][0]["points"] == pytest.approx(0.0196)
    assert detail["trades"][1]["points"] == pytest.approx(-0.0104)
    assert detail["summary"]["captured_points"] == pytest.approx(0.0092)


def test_detail_applies_inclusive_exit_date_filters_to_metrics_and_trades(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    detail = simple_detail(
        f"simple-{RUN_ID}-mt5",
        start="2022-09-20",
        end="2022-09-20",
    )

    assert [trade["id"] for trade in detail["trades"]] == ["T000002"]
    assert detail["summary"]["total_trades"] == 1
    assert detail["summary"]["net_profit"] == -107.0
    assert detail["summary"]["monthly"][0]["month"] == "2022-09"


def test_detail_uses_execution_fills_when_stored_points_are_raw(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    write_run(tmp_path)

    detail = simple_detail(f"simple-{RUN_ID}-mt5")

    assert [trade["points"] for trade in detail["trades"]] == pytest.approx([0.0196, -0.0104])


def test_missing_root_yields_no_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("SIMPLE_BACKTEST_DIR", str(tmp_path / "absent"))

    assert list_simple_runs() == []
