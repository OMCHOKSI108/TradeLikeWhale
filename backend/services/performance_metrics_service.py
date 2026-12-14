from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from typing import Any

from backend.services.performance_metrics_calculations import (
    consecutive_counts,
    daily_performance,
    empty_result,
    equity_curve,
    monthly_performance,
    net_trade_profit,
    ordered_trades,
    sharpe_ratio,
    strategy_breakdown,
    symbol_breakdown,
)
from backend.services.performance_streaks import monthly_streak_stats, streak_stats

_PERIOD_DAYS = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}


class PerformanceMetricsService:
    def __init__(self, *, find_trades: Callable[..., Sequence[Any]]) -> None:
        self._find_trades = find_trades

    def get_metrics(self, *, period: str, symbol: str | None, now: datetime) -> dict[str, Any]:
        start_date = (
            datetime.min if period == "all" else now - timedelta(days=_PERIOD_DAYS.get(period, 30))
        )
        trades = self._find_trades(start_date=start_date, end_date=now, symbol=symbol)
        if trades is None:
            raise TypeError("performance trade repository returned None")
        if not trades:
            return empty_result(period)

        trades = ordered_trades(trades)
        profits = [net_trade_profit(trade) for trade in trades]
        winning = [profit for profit in profits if profit > 0]
        losing = [profit for profit in profits if profit < 0]
        breakeven = [profit for profit in profits if profit == 0]
        gross_wins = sum(winning)
        gross_losses = abs(sum(losing))
        win_rate = len(winning) / len(trades) * 100
        average_win = gross_wins / len(winning) if winning else 0.0
        average_loss = -gross_losses / len(losing) if losing else 0.0
        profit_factor = gross_wins / gross_losses if gross_losses else None
        expectancy = win_rate / 100 * average_win + len(losing) / len(trades) * average_loss
        sharpe = sharpe_ratio(profits)
        curve, max_drawdown, max_drawdown_date = equity_curve(trades)
        consecutive_wins, consecutive_losses = consecutive_counts(profits)
        trade_streaks = streak_stats(profits)
        monthly_streaks = monthly_streak_stats(
            [(row["month"], [row["profit"]]) for row in monthly_performance(trades)]
        )
        durations = [
            (trade.close_time - trade.open_time).total_seconds() / 3600
            for trade in trades
            if trade.open_time and trade.close_time
        ]
        return {
            "period": period,
            "metrics": {
                "total_trades": len(trades),
                "win_rate": round(win_rate, 2),
                "total_profit": round(sum(profits), 2),
                "sharpe_ratio": round(sharpe, 2) if sharpe is not None else None,
                "max_drawdown": round(max_drawdown, 2),
                "expectancy": round(expectancy, 2),
                "profit_factor": round(profit_factor, 2) if profit_factor is not None else None,
                "avg_trade_duration": round(sum(durations) / len(durations), 1) if durations else 0,
                "total_loss": round(-gross_losses, 2),
                "net_profit": round(sum(profits), 2),
                "average_profit": round(average_win, 2),
                "average_loss": round(average_loss, 2),
                "max_drawdown_date": max_drawdown_date,
                "consecutive_wins": consecutive_wins,
                "consecutive_losses": consecutive_losses,
                "max_consecutive_winning_trades": trade_streaks["max_wins"],
                "max_consecutive_losing_trades": trade_streaks["max_losses"],
                "current_winning_trade_streak": trade_streaks["current_wins"],
                "current_losing_trade_streak": trade_streaks["current_losses"],
                "average_winning_streak": round(float(trade_streaks["average_wins"]), 2),
                "average_losing_streak": round(float(trade_streaks["average_losses"]), 2),
                "max_consecutive_winning_months": monthly_streaks["max_wins"],
                "max_consecutive_losing_months": monthly_streaks["max_losses"],
                "current_winning_month_streak": monthly_streaks["current_wins"],
                "current_losing_month_streak": monthly_streaks["current_losses"],
                "largest_win": round(max(winning, default=0.0), 2),
                "largest_loss": round(min(losing, default=0.0), 2),
                "winning_trades": len(winning),
                "losing_trades": len(losing),
                "breakeven_trades": len(breakeven),
            },
            "equity_curve": curve,
            "daily_performance": daily_performance(trades),
            "symbol_breakdown": symbol_breakdown(trades),
            "strategy_breakdown": strategy_breakdown(trades),
            "monthly_performance": monthly_performance(trades),
            "drawdown_periods": [],
        }
