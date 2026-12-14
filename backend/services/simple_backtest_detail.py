"""Build the dashboard detail payload for one simple-backtester run.

Trades and equity are read from the CSV files the runner wrote.  Numbers are
rounded only at the boundary so the JSON stays close to the source artefact.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from backend.services.simple_backtest_artifacts import (
    SimpleRunNotFound,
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


def _points(row: dict[str, Any], point: float) -> float:
    """Return the signed price movement using the actual execution fills.

    Older artifacts stored raw-price points.  When fill columns exist, derive
    the value instead of trusting that stale field; artifacts without fills
    retain the raw-price fallback for compatibility.
    """
    if not point:
        return 0.0
    direction = -1.0 if row.get("side") == "SELL" else 1.0
    entry_value = row.get("entry_fill_price")
    exit_value = row.get("exit_fill_price")
    if entry_value not in (None, "") and exit_value not in (None, ""):
        entry = float(entry_value)
        exit_price = float(exit_value)
    else:
        entry = float(row.get("entry_price") or 0.0)
        exit_price = float(row.get("exit_price") or 0.0)
    return (exit_price - entry) * direction / point


def _trades(directory: Path, manifest: dict[str, Any], profile: str) -> list[dict[str, Any]]:
    path = directory / trades_name(manifest["symbol"], manifest["timeframe"], profile)
    if not path.is_file():
        return []
    trades: list[dict[str, Any]] = []
    balance = float(manifest["metrics"].get("initial_balance") or 0.0)
    contract = manifest.get("contract") or {}
    point = float(contract.get("point") or 0.0)
    with path.open(newline="") as handle:
        for index, row in enumerate(csv.DictReader(handle), start=1):
            try:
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
                        "points": round(_points(row, point), 8),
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
    block = loaded["metrics"]["regimes"][profile]
    equity, abs_dd, pct_dd = equity_series(
        directory / f"equity_curve_{profile}.csv",
        float(manifest["metrics"].get("initial_balance") or 0.0),
    )
    trades, equity, filtered_metrics, filtered_dd, filtered_dd_pct = filtered_window(
        _trades(directory, manifest, profile),
        equity,
        manifest["metrics"],
        start,
        end,
    )
    if filtered_metrics is not None:
        block = {**block, "metrics": filtered_metrics}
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
