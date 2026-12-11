from datetime import datetime
from types import SimpleNamespace

import pytest

from backend.services.performance_metrics_service import PerformanceMetricsService


def _trade(profit: float, symbol: str = "EURUSD"):
    opened = datetime(2026, 12, 1, 10)
    return SimpleNamespace(
        symbol=symbol,
        profit=profit,
        open_time=opened,
        close_time=datetime(2026, 12, 1, 11),
    )


def test_performance_metrics_service_shapes_metrics_and_equity_curve():
    service = PerformanceMetricsService(find_trades=lambda **_: [_trade(10), _trade(-5)])

    result = service.get_metrics(
        period="7d",
        symbol=None,
        now=datetime(2026, 12, 11),
    )

    assert result["period"] == "7d"
    assert result["metrics"]["total_trades"] == 2
    assert result["metrics"]["winning_trades"] == 1
    assert result["equity_curve"][-1]["equity"] == 10005.0
    assert result["symbol_breakdown"][0]["symbol"] == "EURUSD"


def test_performance_metrics_service_preserves_empty_result_and_unknown_period():
    calls: list[dict[str, object]] = []

    def find_trades(**kwargs):
        calls.append(kwargs)
        return []

    service = PerformanceMetricsService(find_trades=find_trades)

    result = service.get_metrics(
        period="unsupported",
        symbol="BTCUSD",
        now=datetime(2026, 12, 11),
    )

    assert result["metrics"]["total_trades"] == 0
    assert result["equity_curve"] == []
    assert calls == [
        {
            "start_date": datetime(2026, 11, 11),
            "end_date": datetime(2026, 12, 11),
            "symbol": "BTCUSD",
        }
    ]


def test_performance_metrics_service_rejects_invalid_repository_result():
    service = PerformanceMetricsService(find_trades=lambda **_: None)

    with pytest.raises(TypeError):
        service.get_metrics(period="30d", symbol=None, now=datetime(2026, 12, 11))
