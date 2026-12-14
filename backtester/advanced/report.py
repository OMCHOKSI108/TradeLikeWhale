"""Metrics and CSV writers for monthly-reset Advanced backtests."""

from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path
from typing import Any

from backtester.advanced.engine import AdvancedMonth
from backtester.simple.trades import SimpleTrade

MONTHLY_FIELDS = [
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
EQUITY_FIELDS = ["month", "time", "bar", "balance", "equity", "open_positions", "drawdown"]


def month_rows(months: list[AdvancedMonth]) -> list[dict[str, Any]]:
    return [
        {key: value for key, value in asdict(month).items() if key != "snapshots"}
        for month in months
    ]


def write_monthly_csv(months: list[AdvancedMonth], path: Path) -> None:
    rows = month_rows(months)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MONTHLY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row[field] for field in MONTHLY_FIELDS} for row in rows)


def write_monthly_equity_csv(months: list[AdvancedMonth], path: Path) -> None:
    """Write every mark-to-market snapshot with its reset-month boundary."""
    rows = [{"month": month.month, **snapshot} for month in months for snapshot in month.snapshots]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EQUITY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row.get(field) for field in EQUITY_FIELDS} for row in rows)


def metrics(
    months: list[AdvancedMonth], trades: list[SimpleTrade], initial: float
) -> dict[str, Any]:
    pnl = sum(month.profit_loss for month in months)
    wins = sum(trade.net_pnl > 0 for trade in trades)
    losses = sum(trade.net_pnl < 0 for trade in trades)
    gross_profit = sum(max(trade.net_pnl, 0.0) for trade in trades)
    gross_loss = abs(sum(min(trade.net_pnl, 0.0) for trade in trades))
    max_dd_pct = (
        max((float(s.get("drawdown", 0.0)) for m in months for s in m.snapshots), default=0.0)
        * 100.0
    )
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
        "max_drawdown_pct": round(max_dd_pct, 8),
        "total_spread_cost": round(sum(trade.spread_cost for trade in trades), 8),
        "total_slippage_cost": round(sum(trade.slippage_cost for trade in trades), 8),
        "total_commission": round(sum(trade.commission for trade in trades), 8),
        "total_gst": round(sum(trade.gst for trade in trades), 8),
        "total_funding_cost": round(sum(trade.funding for trade in trades), 8),
        "total_costs": round(sum(trade.costs for trade in trades), 8),
        "total_points": round(sum(trade.points for trade in trades), 8),
        "best_month": max((month.profit_loss for month in months), default=0.0),
        "worst_month": min((month.profit_loss for month in months), default=0.0),
        "monthly_return_on_reset_pct": (
            round(100 * pnl / (initial * len(months)), 8) if months else 0.0
        ),
    }


def fee_summary_lines(
    summary: dict[str, Any], costs: dict[str, Any], contract: dict[str, Any]
) -> list[str]:
    taker = float(costs.get("taker_fee_rate") or 0.0)
    gst = float(costs.get("gst_rate") or 0.0)
    lines = [
        f"- Contract: `size={contract['size']}` `lot_min={contract['lot_min']}` "
        f"`leverage={contract['leverage']}x`",
        f"- Spread / slippage: `{costs['spread_bps']:.2f} bps` / `{costs['slippage_bps']:.2f} bps`",
    ]
    if taker > 0:
        rt_pct = 2.0 * taker * (1.0 + gst) * 100.0
        lines.append(
            f"- Exchange fees: `taker {taker * 100:.4f}%/side + {gst * 100:.1f}% GST` "
            f"(round trip `{rt_pct:.4f}%` of notional)"
        )
    else:
        lines.append(f"- Commission rate: `${costs['commission_per_lot']:.2f}/lot`")
    lines.append(
        f"- Costs breakdown: `spread=${summary['total_spread_cost']:.2f}` "
        f"`slippage=${summary['total_slippage_cost']:.2f}` "
        f"`commission=${summary['total_commission']:.2f}` "
        f"`gst=${summary['total_gst']:.2f}` `total=${summary['total_costs']:.2f}`"
    )
    return lines


__all__ = [
    "fee_summary_lines",
    "metrics",
    "month_rows",
    "write_monthly_csv",
    "write_monthly_equity_csv",
]
