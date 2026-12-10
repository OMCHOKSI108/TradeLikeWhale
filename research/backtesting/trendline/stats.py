"""Performance, monthly, drawdown and streak statistics."""

import math

from research.backtesting.trendline import curves, streaks
from research.backtesting.trendline.models import BacktestResult, PortfolioResult


def _safe_div(a: float, b: float) -> float:
    return a / b if b else 0.0


def _monthly(curve, trades):
    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    for point in curve:
        month = point["time"][:7]
        starts.setdefault(month, point["balance"])
        ends[month] = point["balance"]
    buckets: dict[str, dict] = {}
    for trade in trades:
        month = trade.exit_time[:7]
        bucket = buckets.setdefault(
            month,
            {
                "net": 0.0,
                "wins": 0,
                "losses": 0,
                "trades": 0,
                "gross_profit": 0.0,
                "gross_loss": 0.0,
            },
        )
        bucket["trades"] += 1
        bucket["net"] += trade.net_pnl
        if trade.net_pnl > 0:
            bucket["wins"] += 1
            bucket["gross_profit"] += trade.net_pnl
        elif trade.net_pnl < 0:
            bucket["losses"] += 1
            bucket["gross_loss"] += -trade.net_pnl
    months = sorted(set(starts) | set(buckets))
    rows = []
    for month in months:
        bucket = buckets.get(
            month,
            {
                "net": 0.0,
                "wins": 0,
                "losses": 0,
                "trades": 0,
                "gross_profit": 0.0,
                "gross_loss": 0.0,
            },
        )
        start = starts.get(month)
        end = ends.get(month)
        rows.append(
            {
                "month": month,
                "start_balance": start,
                "end_balance": end,
                "return_pct": round(100.0 * bucket["net"] / start, 4) if start else 0.0,
                "net_pnl": round(bucket["net"], 6),
                "trades": bucket["trades"],
                "wins": bucket["wins"],
                "losses": bucket["losses"],
                "win_rate": round(100.0 * bucket["wins"] / bucket["trades"], 2)
                if bucket["trades"]
                else 0.0,
                "profit_factor": round(_safe_div(bucket["gross_profit"], bucket["gross_loss"]), 4)
                if bucket["gross_loss"]
                else (round(bucket["gross_profit"], 4) if bucket["gross_profit"] else 0.0),
            }
        )
    return rows


def summarize(result: BacktestResult, calendar: str = "fx") -> dict:
    trades = result.trades
    curve = result.equity_curve
    params = result.params
    net = [t.net_pnl for t in trades]
    wins = [x for x in net if x > 0]
    losses = [x for x in net if x < 0]
    gross_profit = sum(wins)
    gross_loss = -sum(losses)
    final_balance = trades[-1].balance_after if trades else params.initial_balance
    final_equity = curve[-1]["equity"] if curve else params.initial_balance
    _dd_series, dd, dd_pct, peak_time, trough_time = curves.drawdown(curve)
    losing = streaks.longest(trades, True)
    winning = streaks.longest(trades, False)
    monthly = _monthly(curve, trades)
    positive_months = sum(1 for row in monthly if row["net_pnl"] > 0)
    summary = {
        "symbol": params.symbol,
        "timeframe": "15min",
        "data_start": result.data_start,
        "data_end": result.data_end,
        "rows": result.rows,
        "initial_balance": params.initial_balance,
        "final_balance": round(final_balance, 6),
        "final_equity": round(final_equity, 6),
        "net_profit": round(final_balance - params.initial_balance, 6),
        "return_pct": round(100.0 * (final_balance / params.initial_balance - 1.0), 6),
        "gross_profit": round(gross_profit, 6),
        "gross_loss": round(gross_loss, 6),
        "commission": round(sum(t.commission for t in trades), 6),
        "profit_factor": round(_safe_div(gross_profit, gross_loss), 4),
        "total_trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": round(100.0 * len(wins) / len(trades), 2) if trades else 0.0,
        "expectancy": round(_safe_div(sum(net), len(trades)), 6),
        "avg_win": round(_safe_div(gross_profit, len(wins)), 6),
        "avg_loss": round(_safe_div(-gross_loss, len(losses)), 6),
        "best_trade": round(max(net), 6) if net else 0.0,
        "worst_trade": round(min(net), 6) if net else 0.0,
        "total_r": round(sum(t.r_multiple for t in trades), 6),
        "avg_bars_held": round(_safe_div(sum(t.bars_held for t in trades), len(trades)), 2),
        "max_drawdown": round(dd, 6),
        "max_drawdown_pct": round(dd_pct, 6),
        "max_drawdown_peak": peak_time,
        "max_drawdown_trough": trough_time,
        "max_losing_streak": len(losing),
        "max_losing_streak_pnl": round(sum(t.net_pnl for t in losing), 6),
        "max_winning_streak": len(winning),
        "losing_streaks": streaks.top(trades, True),
        "winning_streaks": streaks.top(trades, False, 3),
        "sharpe": round(curves.sharpe(curve, 252.0), 4),
        "exposure_pct": round(100.0 * result.signals.get("bars_in_market", 0) / result.rows, 4),
        "signals": result.signals,
        "skipped": len(result.skipped),
        "positive_months": positive_months,
        "total_months": len(monthly),
        "monthly": monthly,
        "monthly_note": (
            "net_pnl is realized PnL by exit month; return_pct = net_pnl / month-start balance"
        ),
        "calendar": calendar,
    }
    return summary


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
    downside = [r for r in returns if r < 0]
    if not downside:
        return 0.0
    dd = math.sqrt(sum(r * r for r in downside) / len(downside))
    if dd == 0:
        return 0.0
    return mean / dd * math.sqrt(periods)


def summarize_portfolio(result: PortfolioResult) -> dict:
    """Metrics that matter for monthly consistency, not headline return."""
    monthly = result.monthly
    curve = result.equity_curve
    entries = [t for t in result.trades if t.exit_reason != "PARTIAL"]
    partials = [t for t in result.trades if t.exit_reason == "PARTIAL"]
    net = [t.net_pnl for t in entries]
    wins = [x for x in net if x > 0]
    losses = [x for x in net if x < 0]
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
    # Monthly-return Calmar: annualised mean month over the worst peak-to-trough.
    calmar = (mean_month * 12.0) / abs(dd_pct) if dd_pct < 0 else 0.0
    if result.mode == "fixed_monthly":
        total_return_pct = 100.0 * (result.cash_flow + final_balance - initial) / initial
    else:
        total_return_pct = 100.0 * (final_equity / initial - 1.0)
    return {
        "mode": result.mode,
        "symbols": sorted(result.params),
        "data_start": result.data_start,
        "data_end": result.data_end,
        "rows": result.rows,
        "initial_balance": round(result.reset_balance or initial, 4),
        "final_balance": round(final_balance, 4),
        "final_equity": round(final_equity, 4),
        "cash_flow": round(result.cash_flow, 4),
        "total_return_pct": round(total_return_pct, 4),
        "total_trades": len(entries),
        "partial_legs": len(partials),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": round(100.0 * len(wins) / len(entries), 2) if entries else 0.0,
        "gross_profit": round(gross_profit, 4),
        "gross_loss": round(gross_loss, 4),
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else 0.0,
        "expectancy": round(sum(net) / len(entries), 6) if entries else 0.0,
        "max_drawdown": round(dd, 4),
        "max_drawdown_pct": round(dd_pct, 4),
        "max_drawdown_peak": peak_time,
        "max_drawdown_trough": trough_time,
        "sharpe": round(curves.sharpe(curve, 252.0), 4),
        "sortino": round(_sortino(returns, 252.0), 4),
        "calmar_monthly": round(calmar, 4),
        "positive_months": positive,
        "total_months": traded_months,
        "positive_months_pct": round(100.0 * positive / traded_months, 2) if traded_months else 0.0,
        "worst_month_pct": round(worst_month, 4),
        "best_month_pct": round(best_month, 4),
        "mean_month_pct": round(mean_month, 4),
        "skipped": len(result.skipped),
        "skipped_by_reason": skipped_by_reason,
        "signals": result.signals,
        "monthly": monthly,
    }


__all__ = ["summarize", "summarize_portfolio"]
