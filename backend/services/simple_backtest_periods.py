"""Canonical period aggregations for simple backtest detail responses."""

from __future__ import annotations

from typing import Any


def _bucket(key: str, trades: list[dict[str, Any]]) -> dict[str, Any]:
    profits = [float(trade["net_pnl"]) for trade in trades]
    wins = sum(profit > 0 for profit in profits)
    losses = sum(profit < 0 for profit in profits)
    gross_loss = abs(sum(profit for profit in profits if profit < 0))
    return {
        "key": key,
        "net_pnl": round(sum(profits), 8),
        "trades": len(profits),
        "wins": wins,
        "losses": losses,
        "win_rate": round(wins / len(profits) * 100, 8) if profits else 0.0,
        "avg_pnl": round(sum(profits) / len(profits), 8) if profits else 0.0,
        "profit_factor": round(sum(profit for profit in profits if profit > 0) / gross_loss, 8)
        if gross_loss
        else None,
    }


def period_buckets(trades: list[dict[str, Any]], length: int) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for trade in trades:
        key = str(trade.get("exit_time") or trade.get("entry_time") or "")[:length]
        if key:
            groups.setdefault(key, []).append(trade)
    fields = ("key", "net_pnl", "trades", "wins", "losses", "win_rate", "avg_pnl")
    return [
        {name: bucket[name] for name in fields}
        for key in sorted(groups)
        for bucket in [_bucket(key, groups[key])]
    ]


def monthly_rows(trades: list[dict[str, Any]], initial_balance: float) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for trade in trades:
        key = str(trade.get("exit_time") or trade.get("entry_time") or "")[:7]
        if key:
            groups.setdefault(key, []).append(trade)
    balance = initial_balance
    rows: list[dict[str, Any]] = []
    for month in sorted(groups):
        bucket = _bucket(month, groups[month])
        start_balance = balance
        balance += bucket["net_pnl"]
        profits = [float(trade["net_pnl"]) for trade in groups[month]]
        winning = [profit for profit in profits if profit > 0]
        losing = [profit for profit in profits if profit < 0]
        rows.append(
            {
                "month": month,
                "start_balance": round(start_balance, 8),
                "end_balance": round(balance, 8),
                "return_pct": round(bucket["net_pnl"] / start_balance * 100, 8)
                if start_balance
                else None,
                "net_pnl": bucket["net_pnl"],
                "trades": bucket["trades"],
                "wins": bucket["wins"],
                "losses": bucket["losses"],
                "win_rate": bucket["win_rate"],
                "profit_factor": bucket["profit_factor"],
                "average_profit": round(sum(winning) / len(winning), 8) if winning else 0.0,
                "average_loss": round(sum(losing) / len(losing), 8) if losing else 0.0,
            }
        )
    return rows


def metrics_for_trades(trades: list[dict[str, Any]], initial_balance: float) -> dict[str, Any]:
    profits = [float(trade["net_pnl"]) for trade in trades]
    gross = [float(trade.get("gross_pnl") or 0.0) for trade in trades]
    wins = [value for value in profits if value > 0]
    losses = [value for value in profits if value < 0]
    gross_losses = abs(sum(value for value in profits if value < 0))
    balances = [initial_balance]
    balances.extend(initial_balance + sum(profits[:index]) for index in range(1, len(profits) + 1))
    peak = initial_balance
    max_drawdown = 0.0
    for balance in balances:
        peak = max(peak, balance)
        max_drawdown = max(max_drawdown, peak - balance)
    final = balances[-1]
    return {
        "initial_balance": initial_balance,
        "final_equity": final,
        "net_profit": final - initial_balance,
        "total_return_pct": (final - initial_balance) / initial_balance * 100
        if initial_balance
        else 0.0,
        "gross_profit": sum(value for value in gross if value > 0),
        "gross_loss": abs(sum(value for value in gross if value < 0)),
        "total_trades": len(profits),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "win_rate_pct": len(wins) / len(profits) * 100 if profits else 0.0,
        "profit_factor": sum(wins) / gross_losses if gross_losses else None,
        "expectancy": sum(profits) / len(profits) if profits else 0.0,
        "average_win": sum(wins) / len(wins) if wins else 0.0,
        "average_loss": sum(losses) / len(losses) if losses else 0.0,
        "best_trade": max(profits, default=0.0),
        "worst_trade": min(profits, default=0.0),
        "max_drawdown": max_drawdown,
        "max_drawdown_pct": max_drawdown / initial_balance * 100 if initial_balance else 0.0,
        "sharpe": None,
        "exposure_avg_pct": 0.0,
        "rejected_orders": 0,
        "exit_reasons": _exit_reasons(trades),
        "long_trades": sum(trade.get("side") == "BUY" for trade in trades),
        "short_trades": sum(trade.get("side") == "SELL" for trade in trades),
        "total_commission": sum(float(trade.get("commission") or 0.0) for trade in trades),
        "total_gst": sum(float(trade.get("gst") or 0.0) for trade in trades),
        "total_costs": sum(float(trade.get("costs") or 0.0) for trade in trades),
        "average_bars_held": sum(float(trade.get("bars_held") or 0.0) for trade in trades)
        / len(trades)
        if trades
        else 0.0,
        "account_status": "COMPLETED",
    }


def _exit_reasons(trades: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for trade in trades:
        reason = str(trade.get("exit_reason") or "UNKNOWN")
        counts[reason] = counts.get(reason, 0) + 1
    return dict(sorted(counts.items()))


def filtered_window(
    trades: list[dict[str, Any]],
    equity: list[dict[str, Any]],
    base_metrics: dict[str, Any],
    start: str | None,
    end: str | None,
) -> tuple[
    list[dict[str, Any]], list[dict[str, Any]], dict[str, Any] | None, float | None, float | None
]:
    if not start and not end:
        return trades, equity, None, None, None

    def in_range(value: Any) -> bool:
        day = str(value or "")[:10]
        return bool(day) and (not start or day >= start) and (not end or day <= end)

    selected = [
        trade for trade in trades if in_range(trade.get("exit_time") or trade.get("entry_time"))
    ]
    initial = float(base_metrics.get("initial_balance") or 0.0)
    if selected:
        initial = selected[0]["balance_after"] - selected[0]["net_pnl"]
    metrics = metrics_for_trades(selected, initial)
    selected_equity = [point for point in equity if in_range(point.get("time"))]
    return selected, selected_equity, metrics, metrics["max_drawdown"], metrics["max_drawdown_pct"]


__all__ = ["filtered_window", "metrics_for_trades", "monthly_rows", "period_buckets"]
