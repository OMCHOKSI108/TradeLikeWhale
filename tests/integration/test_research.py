from pathlib import Path

import pytest

from apps.worker.research.jobs import execute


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
