"""Metrics for the simple engine, reusing the validated calculator."""

from __future__ import annotations

from typing import Any

import pandas as pd

from backtester.metrics import compute_metrics
from backtester.simple.models import EngineSettings, SimpleResult


def calendar_for(symbol: str) -> str:
    return "crypto" if symbol.startswith(("BTC", "ETH")) else "fx"


def _extras(
    metrics: dict[str, Any], result: SimpleResult, snapshots: list[dict[str, Any]]
) -> dict[str, Any]:
    trades = result.trades
    metrics["time_in_market_pct"] = (
        round(100.0 * sum(1 for snap in snapshots if snap["open_positions"]) / len(snapshots), 8)
        if snapshots
        else 0.0
    )
    metrics["average_bars_held"] = (
        round(sum(trade.bars_held for trade in trades) / len(trades), 8) if trades else 0.0
    )
    metrics["long_trades"] = sum(1 for trade in trades if trade.side == "BUY")
    metrics["short_trades"] = sum(1 for trade in trades if trade.side == "SELL")
    metrics["total_costs"] = round(sum(trade.costs for trade in trades), 8)
    metrics["total_points"] = round(sum(float(trade.points) for trade in trades), 8)
    metrics["liquidated"] = result.liquidated
    metrics["account_status"] = "LIQUIDATED" if result.liquidated else "COMPLETED"
    return metrics


def summarize(result: SimpleResult, settings: EngineSettings) -> dict[str, Any]:
    metrics, *_ = compute_metrics(
        result.snapshots,
        result.trades,
        settings.initial_balance,
        settings.timeframe,
        calendar=calendar_for(settings.symbol),
        rejected_orders=len(result.rejections),
    )
    summary = _extras(metrics, result, result.snapshots)
    summary["max_loss_per_trade"] = settings.max_loss_per_trade
    return summary


def _segment(
    result: SimpleResult,
    settings: EngineSettings,
    snapshots: list[dict[str, Any]],
    trades: list,
    initial_balance: float,
) -> dict[str, Any] | None:
    if not snapshots:
        return None
    metrics, *_ = compute_metrics(
        snapshots,
        trades,
        initial_balance,
        settings.timeframe,
        calendar=calendar_for(settings.symbol),
    )
    subset = SimpleResult(trades, snapshots, [], result.signals)
    summary = _extras(metrics, subset, snapshots)
    summary["max_loss_per_trade"] = settings.max_loss_per_trade
    return summary


def split_summary(
    result: SimpleResult, settings: EngineSettings, split: str | None
) -> dict[str, Any] | None:
    """Chronological train/test metrics.  No parameter fitting happens here."""
    if not split:
        return None
    boundary = pd.Timestamp(split, tz="UTC")
    train_snapshots = [snap for snap in result.snapshots if pd.Timestamp(snap["time"]) < boundary]
    test_snapshots = [snap for snap in result.snapshots if pd.Timestamp(snap["time"]) >= boundary]
    train_trades = [trade for trade in result.trades if pd.Timestamp(trade.entry_time) < boundary]
    test_trades = [trade for trade in result.trades if pd.Timestamp(trade.entry_time) >= boundary]
    test_start = train_snapshots[-1]["equity"] if train_snapshots else settings.initial_balance
    return {
        "split": boundary.isoformat(),
        "train": _segment(
            result, settings, train_snapshots, train_trades, settings.initial_balance
        ),
        "test": _segment(result, settings, test_snapshots, test_trades, float(test_start)),
    }


__all__ = ["calendar_for", "split_summary", "summarize"]
