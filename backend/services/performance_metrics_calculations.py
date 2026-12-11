from __future__ import annotations

import statistics
from collections.abc import Sequence
from typing import Any


def empty_result(period: str) -> dict[str, Any]:
    metrics = {
        "total_trades": 0,
        "win_rate": 0,
        "total_profit": 0,
        "sharpe_ratio": 0,
        "max_drawdown": 0,
        "expectancy": 0,
        "profit_factor": 0,
        "avg_trade_duration": 0,
        "winning_trades": 0,
        "losing_trades": 0,
        "total_loss": 0,
        "net_profit": 0,
        "average_profit": 0,
        "average_loss": 0,
        "max_drawdown_date": "",
        "consecutive_wins": 0,
        "consecutive_losses": 0,
        "largest_win": 0,
        "largest_loss": 0,
    }
    return {
        "period": period,
        "metrics": metrics,
        "equity_curve": [],
        "symbol_breakdown": [],
        "monthly_performance": [],
        "drawdown_periods": [],
    }


def sharpe_ratio(profits: list[float]) -> float:
    if len(profits) <= 1:
        return 0
    standard_deviation = statistics.stdev(profits)
    return statistics.mean(profits) / standard_deviation if standard_deviation else 0


def equity_curve(trades: Sequence[Any]) -> tuple[list[dict[str, Any]], float]:
    running_total = 10000.0
    peak = running_total
    max_drawdown = 0.0
    result: list[dict[str, Any]] = []
    for trade in trades:
        running_total += float(trade.profit)
        peak = max(peak, running_total)
        drawdown = (peak - running_total) / peak * 100 if peak > 0 else 0
        max_drawdown = max(max_drawdown, drawdown)
        when = trade.close_time or trade.open_time
        result.append(
            {
                "date": when.isoformat() if when else None,
                "equity": round(running_total, 2),
                "balance": round(running_total, 2),
                "drawdown": round(drawdown, 2),
            }
        )
    return result, max_drawdown


def symbol_breakdown(trades: Sequence[Any]) -> list[dict[str, Any]]:
    stats: dict[str, dict[str, float]] = {}
    for trade in trades:
        stats.setdefault(trade.symbol, {"trades": 0, "winning": 0, "profit": 0.0})
        stats[trade.symbol]["trades"] += 1
        stats[trade.symbol]["profit"] += float(trade.profit)
        if trade.profit > 0:
            stats[trade.symbol]["winning"] += 1
    return [
        {
            "symbol": symbol,
            "trades": values["trades"],
            "profit": round(values["profit"], 2),
            "win_rate": round(values["winning"] / values["trades"] * 100, 2),
            "profit_factor": 0,
        }
        for symbol, values in stats.items()
    ]
