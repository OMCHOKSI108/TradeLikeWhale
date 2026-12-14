"""Performance statistics computed from deterministic simulated equity."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from backtester.specs import timeframe_seconds


def _round(value: float, digits: int = 8) -> float:
    return round(float(value), digits)


def periods_per_year(timeframe: str, calendar: str = "crypto") -> float:
    days = 365.25 if calendar == "crypto" else 252.0
    return days * 86400 / timeframe_seconds(timeframe)


def drawdown_curve(equity: pd.Series) -> list[dict[str, Any]]:
    running = equity.cummax()
    drawdown = equity / running - 1
    return [
        {"time": stamp.isoformat(), "drawdown_pct": _round(value * 100)}
        for stamp, value in drawdown.items()
    ]


def _return_rows(series: pd.Series) -> list[dict[str, Any]]:
    return [
        {"period": str(stamp.date()), "return_pct": _round(value * 100)}
        for stamp, value in series.items()
    ]


def compute_metrics(
    snapshots: list[dict],
    trades: list,
    initial_balance: float,
    timeframe: str,
    *,
    calendar: str = "crypto",
    rejected_orders: int = 0,
    annualization: float | None = None,
) -> tuple[dict[str, Any], list[dict], list[dict], list[dict]]:
    curve = pd.DataFrame(snapshots)
    if curve.empty:
        raise ValueError("Cannot compute metrics without equity snapshots")
    curve["time"] = pd.to_datetime(curve["time"], utc=True)
    equity = curve.set_index("time")["equity"].astype(float)
    returns = equity.pct_change().replace([math.inf, -math.inf], math.nan).dropna()
    drawdown = equity / equity.cummax() - 1
    max_dd = float(-drawdown.min()) if not drawdown.empty else 0.0
    pnl = pd.Series([float(trade.pnl) for trade in trades], dtype=float)
    gross = pd.Series([float(trade.gross_pnl) for trade in trades], dtype=float)
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    gross_profit = float(gross[gross > 0].sum())
    gross_loss = float(-gross[gross < 0].sum())
    final = float(equity.iloc[-1])
    net = final - initial_balance
    factor = float(wins.sum() / abs(losses.sum())) if not losses.empty else None
    scale = annualization or periods_per_year(timeframe, calendar)
    sharpe: float | None = None
    if len(returns) >= 30:
        deviation = float(returns.std(ddof=1))
        if deviation > 0 and math.isfinite(deviation):
            sharpe = _round(float(returns.mean()) / deviation * math.sqrt(scale), 4)
    related = curve["time"].dt.tz_convert("UTC")
    daily = pd.Series(equity.to_numpy(), index=related).resample("1D").last().pct_change()
    monthly = pd.Series(equity.to_numpy(), index=related).resample("ME").last().pct_change()
    summary = {
        "initial_balance": _round(initial_balance),
        "final_equity": _round(final),
        "net_profit": _round(net),
        "total_return_pct": _round(net / initial_balance * 100) if initial_balance else 0.0,
        "gross_profit": _round(gross_profit),
        "gross_loss": _round(gross_loss),
        "total_trades": int(len(trades)),
        "winning_trades": int(len(wins)),
        "losing_trades": int(len(losses)),
        "win_rate_pct": _round(len(wins) / len(trades) * 100) if len(trades) else 0.0,
        "profit_factor": _round(factor, 4) if factor is not None else None,
        "expectancy": _round(float(pnl.mean())) if len(pnl) else 0.0,
        "average_win": _round(float(wins.mean())) if len(wins) else 0.0,
        "average_loss": _round(float(losses.mean())) if len(losses) else 0.0,
        "best_trade": _round(float(pnl.max())) if len(pnl) else 0.0,
        "worst_trade": _round(float(pnl.min())) if len(pnl) else 0.0,
        "max_drawdown_pct": _round(max_dd * 100),
        "sharpe": sharpe,
        "sharpe_annualization": _round(scale, 2),
        "sharpe_note": None
        if sharpe is not None
        else "requires >=30 returns with nonzero variance",
        "exposure_avg_pct": _round(float(curve["exposure"].mean()) * 100),
        "exposure_max_pct": _round(float(curve["exposure"].max()) * 100),
        "margin_usage_avg_pct": _round(float(curve["margin_usage"].mean()) * 100),
        "margin_usage_max_pct": _round(float(curve["margin_usage"].max()) * 100),
        "total_commission": _round(sum(float(t.commission) for t in trades)),
        "total_gst": _round(sum(float(getattr(t, "gst", 0.0)) for t in trades)),
        "total_spread_cost": _round(sum(float(t.spread_cost) for t in trades)),
        "total_slippage_cost": _round(sum(float(t.slippage_cost) for t in trades)),
        "total_funding_cost": _round(sum(float(getattr(t, "funding_cost", 0.0)) for t in trades)),
        "rejected_orders": int(rejected_orders),
        "exit_reasons": _exit_reasons(trades),
    }
    return (
        summary,
        drawdown_curve(equity),
        _return_rows(daily.dropna()),
        _return_rows(monthly.dropna()),
    )


def _exit_reasons(trades: list) -> dict[str, int]:
    counts: dict[str, int] = {}
    for trade in trades:
        counts[trade.exit_reason] = counts.get(trade.exit_reason, 0) + 1
    return dict(sorted(counts.items()))
