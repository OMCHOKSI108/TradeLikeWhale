"""Build the dashboard detail payload for one simple-backtester run.

Trades and equity are read from the CSV files the runner wrote.  Numbers are
rounded only at the boundary so the JSON stays close to the source artefact.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from backend.services.advanced_backtest_adapter import (
    advanced_blocks,
    advanced_metrics_block,
    is_advanced_run,
)
from backend.services.simple_backtest_artifacts import (
    SimpleRunNotFound,
    equity_name,
    locate,
    trades_name,
)
from backend.services.simple_backtest_equity import equity_series
from backend.services.simple_backtest_manifest import manifest_for
from backend.services.simple_backtest_periods import (
    filtered_window,
    period_buckets,
)
from backend.services.simple_backtest_summary import build_summary


def _points(row: dict[str, Any]) -> float:
    """Return the signed price movement using the actual execution fills.

    Older artifacts stored raw-price or tick-scaled points. When fill columns
    exist, derive the signed price move directly from the fills; artifacts
    without fills retain the raw-price fallback for compatibility.
    """
    direction = -1.0 if row.get("side") == "SELL" else 1.0
    entry_value = row.get("entry_fill_price")
    exit_value = row.get("exit_fill_price")
    if entry_value not in (None, "") and exit_value not in (None, ""):
        entry = float(entry_value)
        exit_price = float(exit_value)
    else:
        entry = float(row.get("entry_price") or 0.0)
        exit_price = float(row.get("exit_price") or 0.0)
    return (exit_price - entry) * direction


def _trades(
    directory: Path, manifest: dict[str, Any], profile: str, *, advanced: bool = False
) -> list[dict[str, Any]]:
    path = directory / trades_name(manifest["symbol"], manifest["timeframe"], profile, advanced=advanced)
    if not path.is_file():
        return []
    trades: list[dict[str, Any]] = []
    initial = float(manifest["metrics"].get("initial_balance") or 0.0)
    balance = initial
    current_month: str | None = None
    with path.open(newline="") as handle:
        for index, row in enumerate(csv.DictReader(handle), start=1):
            try:
                exit_month = str(row.get("exit_time") or row.get("entry_time") or "")[:7]
                if advanced and exit_month and exit_month != current_month:
                    balance = initial
                    current_month = exit_month
                net = float(row.get("net_pnl") or 0.0)
                balance += net
                trades.append(
                    {
                        "id": row.get("trade_id") or f"T{index:06d}",
                        "side": row.get("side"),
                        "entry_time": row.get("entry_time"),
                        "exit_time": row.get("exit_time"),
                        "entry_price": float(row.get("entry_price") or 0.0),
                        "exit_price": float(row.get("exit_price") or 0.0),
                        "entry_fill_price": float(row.get("entry_fill_price") or 0.0),
                        "exit_fill_price": float(row.get("exit_fill_price") or 0.0),
                        "volume": float(row.get("quantity") or 0.0),
                        "quantity": float(row.get("quantity") or 0.0),
                        "exit_reason": row.get("exit_reason"),
                        "bars_held": int(float(row.get("bars_held") or 0)),
                        "gross_pnl": float(row.get("gross_pnl") or 0.0),
                        "commission": float(row.get("commission") or 0.0),
                        "gst": float(row.get("gst") or 0.0),
                        "spread_cost": float(row.get("spread_cost") or 0.0),
                        "slippage_cost": float(row.get("slippage_cost") or 0.0),
                        "funding": float(row.get("funding") or 0.0),
                        "costs": float(row.get("costs") or 0.0),
                        "net_pnl": net,
                        "points": round(_points(row), 8),
                        "balance_after": balance,
                        "sl_initial": None,
                        "tp": None,
                        "r_multiple": 0.0,
                    }
                )
            except (TypeError, ValueError):
                continue
    return trades


def _point_totals(trades: list[dict[str, Any]]) -> dict[str, float]:
    """Signed captured points, never clamped at zero."""
    values = [float(trade["points"]) for trade in trades]
    total = round(sum(values), 8)
    return {
        "captured_points": total,
        "average_points": round(total / len(values), 8) if values else 0.0,
    }


def _extremes(trades: list[dict[str, Any]]) -> dict[str, Any]:
    if not trades:
        return {}
    return {
        "best_trade": max(trades, key=lambda trade: trade["net_pnl"]),
        "worst_trade": min(trades, key=lambda trade: trade["net_pnl"]),
    }


def simple_detail(
    run_id: str,
    *,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    found = locate(run_id)
    if found is None:
        raise SimpleRunNotFound("Run not found")
    directory, profile, loaded = found
    manifest = manifest_for(loaded, profile)
    if manifest is None:
        raise SimpleRunNotFound("Run not found")
    advanced = is_advanced_run(loaded)
    if advanced:
        raw_block = advanced_blocks(loaded)[profile]
        block = {
            **raw_block,
            "metrics": advanced_metrics_block(raw_block["summary"], raw_block.get("months")),
            "label": manifest["fee_regime"].get("label"),
        }
    else:
        block = loaded["metrics"]["regimes"][profile]
    equity, abs_dd, pct_dd = equity_series(
        directory / equity_name(loaded, profile),
        float(manifest["metrics"].get("initial_balance") or 0.0),
    )
    trades, equity, filtered_metrics, filtered_dd, filtered_dd_pct = filtered_window(
        _trades(directory, manifest, profile, advanced=advanced),
        equity,
        manifest["metrics"],
        start,
        end,
    )
    if filtered_metrics is not None:
        block = {**block, "metrics": filtered_metrics}
        if isinstance(block.get("months"), list) and (start or end):
            start_m, end_m = (start or "")[:7], (end or "")[:7]
            block["months"] = [
                m
                for m in block["months"]
                if (not start_m or str(m.get("month", "")) >= start_m)
                and (not end_m or str(m.get("month", "")) <= end_m)
            ]
        abs_dd = filtered_dd or 0.0
        pct_dd = filtered_dd_pct or 0.0
    summary = build_summary(manifest, block, abs_dd, pct_dd, trades)
    summary.update(_point_totals(trades))
    return {
        "manifest": manifest,
        "summary": summary,
        "equity": equity,
        "yearly": period_buckets(trades, 4),
        "daily": period_buckets(trades, 10),
        "extremes": _extremes(trades),
        "trades": trades,
    }


__all__ = ["simple_detail"]
