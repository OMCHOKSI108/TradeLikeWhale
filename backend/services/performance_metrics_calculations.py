from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from backend.services.performance_streaks import monthly_values


def net_trade_profit(trade: Any) -> float:
    """Return realized P&L after charges recorded on the trade."""
    return (
        float(trade.profit)
        + float(getattr(trade, "commission", 0) or 0)
        + float(getattr(trade, "swap", 0) or 0)
    )


def ordered_trades(trades: Sequence[Any]) -> list[Any]:
    return sorted(trades, key=lambda trade: trade.close_time or trade.open_time)


def empty_result(period: str) -> dict[str, Any]:
    metrics = {
        "total_trades": 0,
        "win_rate": 0.0,
        "total_profit": 0.0,
        "sharpe_ratio": None,
        "max_drawdown": 0.0,
        "expectancy": 0.0,
        "profit_factor": None,
        "avg_trade_duration": 0.0,
        "winning_trades": 0,
        "losing_trades": 0,
        "breakeven_trades": 0,
        "total_loss": 0.0,
        "net_profit": 0.0,
        "average_profit": 0.0,
        "average_loss": 0.0,
        "max_drawdown_date": "",
        "consecutive_wins": 0,
        "consecutive_losses": 0,
        "max_consecutive_winning_trades": 0,
        "max_consecutive_losing_trades": 0,
        "current_winning_trade_streak": 0,
        "current_losing_trade_streak": 0,
        "average_winning_streak": 0.0,
        "average_losing_streak": 0.0,
        "max_consecutive_winning_months": 0,
        "max_consecutive_losing_months": 0,
        "current_winning_month_streak": 0,
        "current_losing_month_streak": 0,
        "largest_win": 0.0,
        "largest_loss": 0.0,
    }
    return {
        "period": period,
        "metrics": metrics,
        "equity_curve": [],
        "daily_performance": [],
        "symbol_breakdown": [],
        "strategy_breakdown": [],
        "monthly_performance": [],
        "drawdown_periods": [],
    }


def sharpe_ratio(profits: list[float]) -> float | None:
    if len(profits) < 2:
        return None
    standard_deviation = statistics.stdev(profits)
    return statistics.mean(profits) / standard_deviation if standard_deviation else None


def equity_curve(trades: Sequence[Any]) -> tuple[list[dict[str, Any]], float, str]:
    running_total = 0.0
    peak = 0.0
    max_drawdown = 0.0
    max_drawdown_date = ""
    result: list[dict[str, Any]] = []
    for trade in ordered_trades(trades):
        running_total += net_trade_profit(trade)
        if running_total > peak:
            peak = running_total
        drawdown = (peak - running_total) / peak * 100 if peak > 0 else 0.0
        if drawdown > max_drawdown:
            max_drawdown = drawdown
            when = trade.close_time or trade.open_time
            max_drawdown_date = when.isoformat() if when else ""
        when = trade.close_time or trade.open_time
        result.append(
            {
                "date": when.isoformat() if when else None,
                "equity": round(running_total, 2),
                "balance": round(running_total, 2),
                "drawdown": round(drawdown, 2),
            }
        )
    return result, max_drawdown, max_drawdown_date


def _grouped_breakdown(trades: Sequence[Any], key: str, fallback: str) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for trade in trades:
        value = getattr(trade, key, None) or fallback
        grouped[str(value)].append(net_trade_profit(trade))
    return [_summary_row(name, values, key) for name, values in grouped.items()]


def _summary_row(name: str, profits: list[float], key: str) -> dict[str, Any]:
    wins = [profit for profit in profits if profit > 0]
    losses = [profit for profit in profits if profit < 0]
    gross_loss = abs(sum(losses))
    return {
        key: name,
        "trades": len(profits),
        "winning": len(wins),
        "losing": len(losses),
        "profit": round(sum(profits), 2),
        "win_rate": round(len(wins) / len(profits) * 100, 2) if profits else 0.0,
        "profit_factor": round(sum(wins) / gross_loss, 2) if gross_loss else None,
    }


def symbol_breakdown(trades: Sequence[Any]) -> list[dict[str, Any]]:
    return _grouped_breakdown(trades, "symbol", "Unknown")


def strategy_breakdown(trades: Sequence[Any]) -> list[dict[str, Any]]:
    return _grouped_breakdown(trades, "strategy", "Unattributed")


def daily_performance(trades: Sequence[Any]) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for trade in ordered_trades(trades):
        when = trade.close_time or trade.open_time
        if when:
            grouped[when.date().isoformat()].append(net_trade_profit(trade))
    return [
        {"date": date, "profit": round(sum(values), 2), "trades": len(values)}
        for date, values in sorted(grouped.items())
    ]


def monthly_performance(trades: Sequence[Any]) -> list[dict[str, Any]]:
    return [
        {
            "month": month,
            "profit": round(sum(values), 2),
            "trades": len(values),
            "winning": sum(value > 0 for value in values),
            "losing": sum(value < 0 for value in values),
            "win_rate": round(sum(value > 0 for value in values) / len(values) * 100, 2)
            if values
            else 0.0,
            "profit_factor": (
                round(
                    sum(value for value in values if value > 0)
                    / abs(sum(value for value in values if value < 0)),
                    2,
                )
                if any(value < 0 for value in values)
                else None
            ),
            "average_profit": round(
                sum(value for value in values if value > 0) / sum(value > 0 for value in values), 2
            )
            if any(value > 0 for value in values)
            else 0.0,
            "average_loss": round(
                sum(value for value in values if value < 0) / sum(value < 0 for value in values), 2
            )
            if any(value < 0 for value in values)
            else 0.0,
            "return_pct": None,
        }
        for month, values in monthly_values(trades, net_trade_profit)
    ]


def consecutive_counts(profits: list[float]) -> tuple[int, int]:
    wins = losses = max_wins = max_losses = 0
    for profit in profits:
        if profit > 0:
            wins += 1
            losses = 0
        elif profit < 0:
            losses += 1
            wins = 0
        else:
            wins = losses = 0
        max_wins = max(max_wins, wins)
        max_losses = max(max_losses, losses)
    return max_wins, max_losses
