from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FRONTEND = ROOT / "frontend/src/app/dashboard"


def test_retired_backtest_lab_is_not_referenced_by_dashboard():
    dashboard = (FRONTEND / "_DashboardPage/DashboardPageSection5.tsx").read_text()

    assert "/dashboard/strategies" in dashboard
    assert "Open lab" not in dashboard
    assert not (FRONTEND / "backtests/useBackbackend.tests.ts").exists()
    assert not (FRONTEND / "backtests/_BacktestLab").exists()
