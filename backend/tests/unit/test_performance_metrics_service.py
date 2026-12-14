from datetime import datetime
from types import SimpleNamespace

import pytest

from backend.services.performance_metrics_service import PerformanceMetricsService


def _trade(
    profit: float,
    symbol: str = "EURUSD",
    *,
    opened: datetime | None = None,
    commission: float = 0.0,
    swap: float = 0.0,
    strategy: str | None = None,
):
    opened = opened or datetime(2026, 12, 1, 10)
    return SimpleNamespace(
        symbol=symbol,
        profit=profit,
        commission=commission,
        swap=swap,
        strategy=strategy,
        open_time=opened,
        close_time=opened.replace(hour=11),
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
    assert result["equity_curve"][-1]["equity"] == 5.0
    assert result["symbol_breakdown"][0]["symbol"] == "EURUSD"


def test_metrics_use_net_fees_gross_profit_factor_and_single_percentage_conversion():
    trades = [_trade(10, commission=-1), _trade(-5, commission=-1)]
    service = PerformanceMetricsService(find_trades=lambda **_: trades)

    metrics = service.get_metrics(period="7d", symbol=None, now=datetime(2026, 12, 11))["metrics"]

    assert metrics["total_trades"] == 2
    assert metrics["winning_trades"] == 1
    assert metrics["losing_trades"] == 1
    assert metrics["win_rate"] == 50.0
    assert metrics["net_profit"] == 3.0
    assert metrics["profit_factor"] == pytest.approx(9 / 6)


def test_metrics_report_four_wins_and_eight_losses_as_33_33_percent():
    trades = [_trade(10) for _ in range(4)] + [_trade(-5) for _ in range(8)]

    metrics = PerformanceMetricsService(find_trades=lambda **_: trades).get_metrics(
        period="7d", symbol=None, now=datetime(2026, 12, 11)
    )["metrics"]

    assert metrics["total_trades"] == 12
    assert metrics["winning_trades"] + metrics["losing_trades"] == metrics["total_trades"]
    assert metrics["win_rate"] == 33.33


def test_metrics_handle_all_wins_and_all_losses_without_fake_extremes():
    all_wins = PerformanceMetricsService(
        find_trades=lambda **_: [_trade(1), _trade(2), _trade(3)]
    ).get_metrics(period="all", symbol=None, now=datetime(2026, 12, 11))
    all_losses = PerformanceMetricsService(
        find_trades=lambda **_: [_trade(-1), _trade(-2), _trade(-3)]
    ).get_metrics(period="all", symbol=None, now=datetime(2026, 12, 11))

    assert all_wins["metrics"]["profit_factor"] is None
    assert all_wins["metrics"]["largest_loss"] == 0
    assert all_losses["metrics"]["profit_factor"] == 0
    assert all_losses["metrics"]["largest_win"] == 0


def test_metrics_sort_trades_and_build_daily_strategy_and_symbol_breakdowns():
    late_loss = _trade(
        -5,
        symbol="BTCUSD",
        opened=datetime(2026, 12, 3, 10),
        strategy="TrendlineBreakTrendVol",
    )
    early_win = _trade(
        10,
        symbol="EURUSD",
        opened=datetime(2026, 12, 1, 10),
        strategy=None,
    )
    result = PerformanceMetricsService(find_trades=lambda **_: [late_loss, early_win]).get_metrics(
        period="7d", symbol=None, now=datetime(2026, 12, 11)
    )

    assert result["equity_curve"][0]["date"].startswith("2026-12-01")
    assert result["daily_performance"] == [
        {"date": "2026-12-01", "profit": 10.0, "trades": 1},
        {"date": "2026-12-03", "profit": -5.0, "trades": 1},
    ]
    assert result["symbol_breakdown"] == [
        {
            "symbol": "EURUSD",
            "trades": 1,
            "winning": 1,
            "losing": 0,
            "profit": 10.0,
            "win_rate": 100.0,
            "profit_factor": None,
        },
        {
            "symbol": "BTCUSD",
            "trades": 1,
            "winning": 0,
            "losing": 1,
            "profit": -5.0,
            "win_rate": 0.0,
            "profit_factor": 0.0,
        },
    ]
    assert result["strategy_breakdown"][0]["strategy"] == "Unattributed"
    assert result["strategy_breakdown"][1]["strategy"] == "TrendlineBreakTrendVol"


def test_metrics_return_na_for_insufficient_sharpe_and_zero_loss_profit_factor():
    result = PerformanceMetricsService(find_trades=lambda **_: [_trade(5)]).get_metrics(
        period="7d", symbol=None, now=datetime(2026, 12, 11)
    )

    assert result["metrics"]["sharpe_ratio"] is None
    assert result["metrics"]["profit_factor"] is None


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
