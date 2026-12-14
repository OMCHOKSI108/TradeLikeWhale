"""Stable artifacts for the Advanced LuxAlgo monthly-reset run."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from backtester.advanced.engine import AdvancedMonth
from backtester.simple.trades import SimpleTrade, write_trades


def month_rows(months: list[AdvancedMonth]) -> list[dict[str, Any]]:
    return [
        {key: value for key, value in asdict(month).items() if key != "snapshots"}
        for month in months
    ]


def write_monthly_csv(months: list[AdvancedMonth], path: Path) -> None:
    rows = month_rows(months)
    fields = [
        "month",
        "ending_balance",
        "profit_loss",
        "withdrawal",
        "deposit",
        "trades",
        "winning_trades",
        "losing_trades",
        "costs",
        "points",
        "rejected_orders",
    ]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row[field] for field in fields} for row in rows)


def write_monthly_equity_csv(months: list[AdvancedMonth], path: Path) -> None:
    """Write every mark-to-market snapshot with its reset-month boundary."""
    rows = [{"month": month.month, **snapshot} for month in months for snapshot in month.snapshots]
    fields = ["month", "time", "bar", "balance", "equity", "open_positions", "drawdown"]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row.get(field) for field in fields} for row in rows)


def metrics(
    months: list[AdvancedMonth], trades: list[SimpleTrade], initial: float
) -> dict[str, Any]:
    pnl = sum(month.profit_loss for month in months)
    wins = sum(trade.net_pnl > 0 for trade in trades)
    losses = sum(trade.net_pnl < 0 for trade in trades)
    gross_profit = sum(max(trade.net_pnl, 0.0) for trade in trades)
    gross_loss = abs(sum(min(trade.net_pnl, 0.0) for trade in trades))
    return {
        "mode": "ADVANCED_MONTHLY_RESET",
        "initial_monthly_balance": initial,
        "months": len(months),
        "overall_profit_loss": round(pnl, 8),
        "total_withdrawals": round(sum(month.withdrawal for month in months), 8),
        "total_deposits": round(sum(month.deposit for month in months), 8),
        "total_trades": len(trades),
        "winning_trades": wins,
        "losing_trades": losses,
        "win_rate_pct": round(100 * wins / len(trades), 8) if trades else 0.0,
        "gross_profit": round(gross_profit, 8),
        "gross_loss": round(gross_loss, 8),
        "profit_factor": round(gross_profit / gross_loss, 8) if gross_loss else None,
        "total_costs": round(sum(trade.costs for trade in trades), 8),
        "total_points": round(sum(trade.points for trade in trades), 8),
        "best_month": max((month.profit_loss for month in months), default=0.0),
        "worst_month": min((month.profit_loss for month in months), default=0.0),
        "monthly_return_on_reset_pct": round(100 * pnl / (initial * len(months)), 8)
        if months
        else 0.0,
    }


def render_report(
    *,
    run_id: str,
    symbol: str,
    timeframe: str,
    data: dict[str, Any],
    config: dict[str, Any],
    summary: dict[str, Any],
    months: list[AdvancedMonth],
) -> str:
    lines = [
        f"# Advanced LUXALGO backtest — {symbol} {timeframe}",
        "",
        f"- Run ID: `{run_id}`",
        "- Broker: `DELTA`",
        f"- Data: `{data['path']}` ({data['start']} → {data['end']})",
        f"- Data SHA-256: `{data['sha256']}`",
        f"- Monthly reset balance: `${config['monthly_reset_balance']:.2f}`",
        f"- Maximum modeled loss per trade: `${config['max_loss_per_trade']:.2f}`",
        "",
        "## Monthly reset policy",
        "",
        "Each calendar month starts with $100. Surplus is withdrawn at month end;",
        "a shortfall is deposited so the next month starts at exactly $100.",
        "Overall profit/loss is the sum of each month's ending balance minus $100.",
        "",
        "## Summary",
        "",
        f"- Overall profit/loss: `${summary['overall_profit_loss']:.2f}`",
        f"- Withdrawals: `${summary['total_withdrawals']:.2f}`",
        f"- Deposits: `${summary['total_deposits']:.2f}`",
        f"- Trades: `{summary['total_trades']}`",
        f"- Win rate: `{summary['win_rate_pct']:.2f}%`",
        f"- Profit factor: `{summary['profit_factor']}`",
        f"- Total costs: `${summary['total_costs']:.2f}`",
        "",
        "## Monthly performance",
        "",
        "| Month | Ending | P&L | Withdraw | Deposit | Trades | Wins | Losses | Costs | Points |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| {month.month} | ${month.ending_balance:.2f} | ${month.profit_loss:.2f} | "
        f"${month.withdrawal:.2f} | ${month.deposit:.2f} | {month.trades} | "
        f"{month.winning_trades} | {month.losing_trades} | ${month.costs:.2f} | "
        f"{month.points:.2f} |"
        for month in months
    )
    lines += [
        "",
        "## Method",
        "",
        "- Entry alerts are the supplied Pine `upos > upos[1]` and `dnos > dnos[1]` transitions.",
        "- The indicator is evaluated on closed candles with no backpainting.",
        "- Entries fill at the next candle open.",
        "- Stop/target execution, Delta fees, GST, spread and slippage are explicit assumptions.",
        "- A $5 value is a maximum modeled stop risk, not a requirement to lose $5.",
        "- Historical results are not a profitability guarantee.",
        "",
    ]
    return "\n".join(lines)


def write_artifacts(
    directory: Path,
    *,
    run_id: str,
    symbol: str,
    timeframe: str,
    data: dict[str, Any],
    config: dict[str, Any],
    summary: dict[str, Any],
    months: list[AdvancedMonth],
    trades: list[SimpleTrade],
    manifest: dict[str, Any],
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    write_trades(trades, directory / f"trades_{symbol}_{timeframe}_delta.csv")
    write_monthly_csv(months, directory / "monthly_performance.csv")
    write_monthly_equity_csv(months, directory / "monthly_equity.csv")
    (directory / "metrics.json").write_text(
        json.dumps({"summary": summary, "months": month_rows(months)}, indent=2, sort_keys=True)
        + "\n"
    )
    (directory / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    (directory / "report.md").write_text(
        render_report(
            run_id=run_id,
            symbol=symbol,
            timeframe=timeframe,
            data=data,
            config=config,
            summary=summary,
            months=months,
        )
    )


__all__ = [
    "metrics",
    "month_rows",
    "write_artifacts",
    "write_monthly_csv",
    "write_monthly_equity_csv",
]
