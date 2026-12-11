"""Trade-focused Markdown sections for reproducible backtest reports."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def _pnl(trade: dict[str, Any]) -> float:
    return float(trade.get("pnl", trade.get("net_pnl", 0.0)))


def _holding_hours(trade: dict[str, Any]) -> float:
    entry = datetime.fromisoformat(str(trade["entry_time"]).replace("Z", "+00:00"))
    exit = datetime.fromisoformat(str(trade["exit_time"]).replace("Z", "+00:00"))
    return (exit - entry).total_seconds() / 3600


def render_trade_sections(trades: list[dict[str, Any]]) -> list[str]:
    if not trades:
        return []
    average = sum(_holding_hours(trade) for trade in trades) / len(trades)
    lines = [
        f"- Average holding time: {average:.1f} hours",
        "",
        "## Long vs short",
        "",
        "| Side | Trades | Net P&L | Win rate |",
        "| --- | ---: | ---: | ---: |",
    ]
    for side in ("BUY", "SELL"):
        side_trades = [trade for trade in trades if str(trade.get("side")) == side]
        if not side_trades:
            continue
        wins = sum(_pnl(trade) > 0 for trade in side_trades)
        lines.append(
            f"| {side} | {len(side_trades)} | {sum(_pnl(trade) for trade in side_trades)} | "
            f"{wins / len(side_trades) * 100:.2f}% |"
        )
    lines.extend(
        [
            "",
            "## Largest wins and losses",
            "",
            "| Kind | P&L | Reason |",
            "| --- | ---: | --- |",
        ]
    )
    for kind, selected in (
        ("win", sorted(trades, key=_pnl, reverse=True)[:10]),
        ("loss", sorted(trades, key=_pnl)[:10]),
    ):
        for trade in selected:
            lines.append(f"| {kind} | {_pnl(trade)} | {trade.get('exit_reason', '')} |")
    return lines
