from datetime import datetime
from types import SimpleNamespace

import pytest

from backend.services.performance_metrics_service import PerformanceMetricsService


def trade(profit: float, opened: datetime) -> SimpleNamespace:
    return SimpleNamespace(
        symbol="EURUSD",
        profit=profit,
        commission=0.0,
        swap=0.0,
        strategy=None,
        open_time=opened,
        close_time=opened.replace(hour=11),
    )


def test_metrics_include_trade_and_calendar_month_streak_statistics():
    trades = [
        trade(10, datetime(2026, 1, 1, 10)),
        trade(5, datetime(2026, 1, 2, 10)),
        trade(-3, datetime(2026, 2, 1, 10)),
        trade(-4, datetime(2026, 3, 1, 10)),
        trade(8, datetime(2026, 4, 1, 10)),
        trade(7, datetime(2026, 5, 1, 10)),
        trade(6, datetime(2026, 5, 2, 10)),
    ]

    metrics = PerformanceMetricsService(find_trades=lambda **_: trades).get_metrics(
        period="all", symbol=None, now=datetime(2026, 12, 11)
    )["metrics"]

    assert metrics["max_consecutive_winning_trades"] == 3
    assert metrics["max_consecutive_losing_trades"] == 2
    assert metrics["current_winning_trade_streak"] == 3
    assert metrics["average_winning_streak"] == pytest.approx(2.5)
    assert metrics["average_losing_streak"] == pytest.approx(2.0)
    assert metrics["max_consecutive_winning_months"] == 2
    assert metrics["max_consecutive_losing_months"] == 2
    assert metrics["current_winning_month_streak"] == 2
    assert metrics["current_losing_month_streak"] == 0


def test_monthly_performance_exposes_complete_profit_statistics_and_zero_month_break():
    trades = [trade(10, datetime(2026, 1, 1, 10)), trade(-4, datetime(2026, 3, 1, 10))]

    result = PerformanceMetricsService(find_trades=lambda **_: trades).get_metrics(
        period="all", symbol=None, now=datetime(2026, 12, 11)
    )

    assert result["monthly_performance"] == [
        {
            "month": "2026-01",
            "profit": 10.0,
            "trades": 1,
            "winning": 1,
            "losing": 0,
            "win_rate": 100.0,
            "profit_factor": None,
            "average_profit": 10.0,
            "average_loss": 0.0,
            "return_pct": None,
        },
        {
            "month": "2026-02",
            "profit": 0.0,
            "trades": 0,
            "winning": 0,
            "losing": 0,
            "win_rate": 0.0,
            "profit_factor": None,
            "average_profit": 0.0,
            "average_loss": 0.0,
            "return_pct": None,
        },
        {
            "month": "2026-03",
            "profit": -4.0,
            "trades": 1,
            "winning": 0,
            "losing": 1,
            "win_rate": 0.0,
            "profit_factor": 0.0,
            "average_profit": 0.0,
            "average_loss": -4.0,
            "return_pct": None,
        },
    ]
