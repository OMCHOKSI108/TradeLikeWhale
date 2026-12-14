"""Adapt Advanced monthly-reset backtest artifacts into the dashboard API shape."""

from __future__ import annotations

from typing import Any


def is_advanced_run(loaded: dict[str, Any]) -> bool:
    """Return True when the loaded run directory was produced by backtester.advanced."""
    engine = str(loaded.get("record", {}).get("engine") or "")
    return engine.startswith("advanced")


def advanced_blocks(loaded: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return per-profile ``{summary, months}`` blocks for a single or multi-broker run."""
    metrics = loaded.get("metrics") or {}
    if isinstance(metrics.get("regimes"), dict):
        return {
            str(k): v
            for k, v in metrics["regimes"].items()
            if isinstance(v, dict) and isinstance(v.get("summary"), dict)
        }
    summary = metrics.get("summary")
    if not isinstance(summary, dict):
        return {}
    profile = str(summary.get("broker") or loaded.get("record", {}).get("broker") or "delta")
    return {profile: metrics}


def advanced_equity_filename(loaded: dict[str, Any], profile: str) -> str:
    """Return the monthly equity CSV filename written by backtester.advanced."""
    return "monthly_equity.csv" if len(advanced_blocks(loaded)) <= 1 else f"monthly_equity_{profile}.csv"


def advanced_metrics_block(
    summary: dict[str, Any], months: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """Normalize Advanced summary metrics onto the dashboard metrics keys."""
    initial = float(summary.get("initial_monthly_balance") or 0.0)
    overall_pnl = float(summary.get("overall_profit_loss") or 0.0)
    ending_balance = (
        round(float(months[-1].get("ending_balance") or 0.0), 8) if months else initial
    )
    trades = int(summary.get("total_trades") or 0)
    return {
        **summary,
        "initial_balance": initial,
        "final_equity": ending_balance,
        "overall_balance": ending_balance,
        "net_profit": overall_pnl,
        "total_return_pct": summary.get("monthly_return_on_reset_pct"),
        "expectancy": round(overall_pnl / trades, 8) if trades else 0.0,
        "account_status": "MONTHLY_RESET",
    }


def advanced_monthly_rows(
    months: list[dict[str, Any]], reset_balance: float
) -> list[dict[str, Any]]:
    """Shape stored Advanced monthly summary rows for the frontend visualization."""
    rows: list[dict[str, Any]] = []
    for item in months:
        pnl = float(item.get("profit_loss") or 0.0)
        trades = int(item.get("trades") or 0)
        wins = int(item.get("winning_trades") or 0)
        losses = int(item.get("losing_trades") or 0)
        rows.append(
            {
                "month": str(item.get("month") or ""),
                "start_balance": round(reset_balance, 8),
                "end_balance": round(float(item.get("ending_balance") or 0.0), 8),
                "return_pct": round(pnl / reset_balance * 100.0, 8) if reset_balance else None,
                "net_pnl": round(pnl, 8),
                "deposit": round(float(item.get("deposit") or 0.0), 8),
                "withdrawal": round(float(item.get("withdrawal") or 0.0), 8),
                "trades": trades,
                "wins": wins,
                "losses": losses,
                "win_rate": round(wins / trades * 100.0, 8) if trades else 0.0,
                "profit_factor": None,
                "costs": round(float(item.get("costs") or 0.0), 8),
                "points": round(float(item.get("points") or 0.0), 8),
                "rejected_orders": int(item.get("rejected_orders") or 0),
            }
        )
    return rows


__all__ = [
    "advanced_blocks",
    "advanced_equity_filename",
    "advanced_metrics_block",
    "advanced_monthly_rows",
    "is_advanced_run",
]
