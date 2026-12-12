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


def _points(row: dict[str, Any], point: float) -> float:
    """Stored points when present; otherwise derive them for older runs."""
    stored = row.get("points")
    if stored not in (None, ""):
        try:
            return float(stored)
        except ValueError:
            pass
    if not point:
        return 0.0
    direction = -1.0 if row.get("side") == "SELL" else 1.0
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


def _summary(
    manifest: dict[str, Any], block: dict[str, Any], abs_dd: float, pct_dd: float
) -> dict[str, Any]:
    metrics = block["metrics"]
    return {
        "symbol": manifest["symbol"],
        "timeframe": manifest["timeframe"],
        "data_start": manifest["window"]["start"],
        "data_end": manifest["window"]["end"],
        "rows": manifest["window"]["rows"],
        "initial_balance": metrics.get("initial_balance"),
        "final_balance": metrics.get("final_equity"),
        "final_equity": metrics.get("final_equity"),
        "net_profit": metrics.get("net_profit"),
        "return_pct": metrics.get("total_return_pct"),
        "gross_profit": metrics.get("gross_profit"),
        "gross_loss": metrics.get("gross_loss"),
        "commission": metrics.get("total_commission"),
        "profit_factor": metrics.get("profit_factor"),
        "total_trades": metrics.get("total_trades"),
        "wins": metrics.get("winning_trades"),
        "losses": metrics.get("losing_trades"),
        "win_rate": metrics.get("win_rate_pct"),
        "expectancy": metrics.get("expectancy"),
        "avg_win": metrics.get("average_win"),
        "avg_loss": metrics.get("average_loss"),
        "best_trade": metrics.get("best_trade"),
        "worst_trade": metrics.get("worst_trade"),
        "total_r": None,
        "avg_bars_held": metrics.get("average_bars_held"),
        "max_drawdown": round(abs_dd, 8),
        "max_drawdown_pct": metrics.get("max_drawdown_pct", round(pct_dd, 8)),
        "max_drawdown_peak": None,
        "max_drawdown_trough": None,
        "max_losing_streak": None,
        "max_losing_streak_pnl": None,
        "max_winning_streak": None,
        "sharpe": metrics.get("sharpe"),
        "exposure_pct": metrics.get("exposure_avg_pct"),
        "skipped": metrics.get("rejected_orders"),
        "positive_months": None,
        "total_months": None,
        "monthly": [],
        "rules": {},
        "regime": manifest["fee_regime"]["profile"],
        "regime_label": block.get("label"),
        "exit_reasons": metrics.get("exit_reasons") or {},
        "long_trades": metrics.get("long_trades"),
        "short_trades": metrics.get("short_trades"),
        "costs": block.get("costs", {}),
        "split": block.get("split"),
    }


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


def simple_detail(run_id: str) -> dict[str, Any]:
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
    trades = _trades(directory, manifest, profile)
    summary = _summary(manifest, block, abs_dd, pct_dd)
    summary.update(_point_totals(trades))
    return {
        "manifest": manifest,
        "summary": summary,
        "equity": equity,
        "yearly": [],
        "daily": [],
        "extremes": _extremes(trades),
        "trades": trades,
    }


__all__ = ["simple_detail"]
