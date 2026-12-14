from pathlib import Path

import pytest

from backend.tests.artifacts import skip_without
from backend.worker.research.jobs import execute

pytestmark = skip_without(
    "data/15min_time/EURUSD_15min.csv",
    "data/1hr_time/BTCUSD#_1hr.csv",
)


@pytest.mark.parametrize("kind", ["backtest", "ma_atr"])
def test_backtest_runs_offline_and_writes_reproducible_report(tmp_path, monkeypatch, kind):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    monkeypatch.setenv("DATA_DIR", str(Path("data").resolve()))
    job = {
        "id": "offline-test",
        "payload": {
            "kind": kind,
            "symbol": "EURUSD",
            "timeframe": "15min",
            "candles": 500,
            "parameters": {},
            "trials": 1,
            "monte_carlo_runs": 10,
            "seed": 42,
        },
    }
    result = execute(job)
    first = (tmp_path / result["report"]).read_text()
    execute(job)
    assert (tmp_path / result["report"]).read_text() == first


def test_strategy_backtest_job_is_reproducible(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    monkeypatch.setenv("DATA_DIR", str(Path("data").resolve()))
    job = {
        "id": "strategy-backtest",
        "payload": {
            "kind": "strategy_backtest",
            "symbol": "BTCUSD",
            "timeframe": "1hr",
            "start": "2025-06-01",
            "end": "2025-08-01",
            "initial_balance": 10000,
            "strategy": "EnsembleBestStrategy",
            "parameters": {},
            "sizing_mode": "fixed",
            "lot": 0.01,
            "risk_percent": 1.0,
            "spread": 2.0,
            "slippage_bps": 1.0,
            "commission_per_lot": 0.0,
            "delay_bars": 1,
            "sl_atr": 1.5,
            "tp_atr": 2.0,
            "max_positions": 5,
            "seed": 42,
        },
    }
    result = execute(job)
    report = tmp_path / result["report"]
    assert report.is_file()
    assert result["metrics"]["total_trades"] > 0
    assert (tmp_path / result["equity"]).is_file()
    assert (tmp_path / result["drawdown"]).is_file()
    first = report.read_text()
    execute(job)
    assert report.read_text() == first
