from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from typing import Any

from backend.services.performance_metrics_calculations import (
    empty_result,
    equity_curve,
    sharpe_ratio,
    symbol_breakdown,
)

_PERIOD_DAYS = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}


class PerformanceMetricsService:
    def __init__(
        self,
        *,
        find_trades: Callable[..., Sequence[Any]],
    ) -> None:
        self._find_trades = find_trades

    def get_metrics(
        self,
        *,
        period: str,
        symbol: str | None,
        now: datetime,
    ) -> dict[str, Any]:
        start_date = (
            datetime.min if period == "all" else now - timedelta(days=_PERIOD_DAYS.get(period, 30))
        )
        trades = self._find_trades(
            start_date=start_date,
            end_date=now,
            symbol=symbol,
        )
        if trades is None:
            raise TypeError("performance trade repository returned None")
        if not trades:
            return empty_result(period)

        profits = [float(trade.profit) for trade in trades]
        winning = [trade for trade in trades if trade.profit > 0]
        losing = [trade for trade in trades if trade.profit <= 0]
        total_profit = sum(profits)
        win_rate = len(winning) / len(trades) * 100
        average_win = sum(float(trade.profit) for trade in winning) / len(winning) if winning else 0
        average_loss = sum(float(trade.profit) for trade in losing) / len(losing) if losing else 0
        profit_factor = -average_win / average_loss if average_loss < 0 else 0
        expectancy = win_rate / 100 * average_win + (100 - win_rate) / 100 * average_loss
        sharpe = sharpe_ratio(profits)
        curve, max_drawdown = equity_curve(trades)
        durations = [
            (trade.close_time - trade.open_time).total_seconds() / 3600
            for trade in trades
            if trade.open_time and trade.close_time
        ]
        breakdown = symbol_breakdown(trades)
        return {
            "period": period,
            "metrics": {
                "total_trades": len(trades),
                "win_rate": round(win_rate, 2),
                "total_profit": round(total_profit, 2),
                "sharpe_ratio": round(sharpe, 2),
                "max_drawdown": round(max_drawdown, 2),
                "expectancy": round(expectancy, 2),
                "profit_factor": round(profit_factor, 2),
                "avg_trade_duration": round(sum(durations) / len(durations), 1) if durations else 0,
                "total_loss": 0,
                "net_profit": round(total_profit, 2),
                "average_profit": round(average_win, 2),
                "average_loss": round(average_loss, 2),
                "max_drawdown_date": "",
                "consecutive_wins": 0,
                "consecutive_losses": 0,
                "largest_win": round(max(profits), 2),
                "largest_loss": round(min(profits), 2),
                "winning_trades": len(winning),
                "losing_trades": len(losing),
            },
            "equity_curve": curve,
            "symbol_breakdown": breakdown,
            "monthly_performance": [],
            "drawdown_periods": [],
        }
