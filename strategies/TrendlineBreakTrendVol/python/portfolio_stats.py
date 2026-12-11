"""Portfolio-level performance statistics."""

from __future__ import annotations

import math

from strategies.TrendlineBreakTrendVol.python import curves
from strategies.TrendlineBreakTrendVol.python.models import PortfolioResult


def _daily_returns(curve) -> list[float]:
    daily: dict[str, float] = {}
    for point in curve:
        daily[point["time"][:10]] = point["equity"]
    values = list(daily.values())
    return [values[i] / values[i - 1] - 1.0 for i in range(1, len(values)) if values[i - 1] > 0]


def _sortino(returns: list[float], periods: float) -> float:
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    downside = [value for value in returns if value < 0]
    if not downside:
        return 0.0
    deviation = math.sqrt(sum(value * value for value in downside) / len(downside))
    return mean / deviation * math.sqrt(periods) if deviation else 0.0


def summarize_portfolio(result: PortfolioResult) -> dict:
    """Metrics that matter for monthly consistency, not headline return."""
    monthly = result.monthly
    curve = result.equity_curve
    entries = [trade for trade in result.trades if trade.exit_reason != "PARTIAL"]
    partials = [trade for trade in result.trades if trade.exit_reason == "PARTIAL"]
    net = [trade.net_pnl for trade in entries]
    wins = [value for value in net if value > 0]
    losses = [value for value in net if value < 0]
    gross_profit = sum(wins)
    gross_loss = -sum(losses)
    if result.reset_balance:
        initial = float(result.reset_balance)
    elif curve:
        initial = float(curve[0]["balance"])
    else:
        initial = float(entries[0].balance_after) if entries else 0.0
    final_balance = curve[-1]["balance"] if curve else initial
    final_equity = curve[-1]["equity"] if curve else initial
    _series, dd, dd_pct, peak_time, trough_time = curves.drawdown(curve)
    returns = _daily_returns(curve)
    monthly_returns = [row["return_pct"] for row in monthly]
    positive = sum(1 for row in monthly if row["net_pnl"] > 0)
    skipped_by_reason: dict[str, int] = {}
    for row in result.skipped:
        skipped_by_reason[row["reason"]] = skipped_by_reason.get(row["reason"], 0) + 1
    traded_months = len(monthly)
    mean_month = sum(monthly_returns) / traded_months if traded_months else 0.0
    worst_month = min(monthly_returns) if monthly_returns else 0.0
    best_month = max(monthly_returns) if monthly_returns else 0.0
    calmar = (mean_month * 12.0) / abs(dd_pct) if dd_pct < 0 else 0.0
    if result.mode == "fixed_monthly":
        total_return_pct = 100.0 * (result.cash_flow + final_balance - initial) / initial
    else:
        total_return_pct = 100.0 * (final_equity / initial - 1.0)
    return {
        "mode": result.mode, "symbols": sorted(result.params),
        "data_start": result.data_start, "data_end": result.data_end, "rows": result.rows,
        "initial_balance": round(result.reset_balance or initial, 4),
        "final_balance": round(final_balance, 4), "final_equity": round(final_equity, 4),
        "cash_flow": round(result.cash_flow, 4), "total_return_pct": round(total_return_pct, 4),
        "total_trades": len(entries), "partial_legs": len(partials),
        "wins": len(wins), "losses": len(losses),
        "win_rate": round(100.0 * len(wins) / len(entries), 2) if entries else 0.0,
        "gross_profit": round(gross_profit, 4), "gross_loss": round(gross_loss, 4),
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else 0.0,
        "expectancy": round(sum(net) / len(entries), 6) if entries else 0.0,
        "max_drawdown": round(dd, 4), "max_drawdown_pct": round(dd_pct, 4),
        "max_drawdown_peak": peak_time, "max_drawdown_trough": trough_time,
        "sharpe": round(curves.sharpe(curve, 252.0), 4),
        "sortino": round(_sortino(returns, 252.0), 4), "calmar_monthly": round(calmar, 4),
        "positive_months": positive, "total_months": traded_months,
        "positive_months_pct": round(100.0 * positive / traded_months, 2) if traded_months else 0.0,
        "worst_month_pct": round(worst_month, 4), "best_month_pct": round(best_month, 4),
        "mean_month_pct": round(mean_month, 4), "skipped": len(result.skipped),
        "skipped_by_reason": skipped_by_reason, "signals": result.signals, "monthly": monthly,
    }
