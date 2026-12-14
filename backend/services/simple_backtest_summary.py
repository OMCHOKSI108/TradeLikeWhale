"""Shape canonical summary fields for a simple backtest detail response."""

from __future__ import annotations

from typing import Any

from backend.services.advanced_backtest_adapter import advanced_monthly_rows
from backend.services.simple_backtest_periods import monthly_rows


def build_summary(
    manifest: dict[str, Any],
    block: dict[str, Any],
    abs_dd: float,
    pct_dd: float,
    trades: list[dict[str, Any]],
) -> dict[str, Any]:
    metrics = block["metrics"]
    initial = float(metrics.get("initial_balance") or 0.0)
    months_raw = block.get("months")
    monthly = (
        advanced_monthly_rows(months_raw, initial)
        if isinstance(months_raw, list)
        else monthly_rows(trades, initial)
    )
    overall_balance = metrics.get("overall_balance", metrics.get("final_equity"))
    return {
        "symbol": manifest["symbol"],
        "timeframe": manifest["timeframe"],
        "data_start": manifest["window"]["start"],
        "data_end": manifest["window"]["end"],
        "rows": manifest["window"]["rows"],
        "mode": metrics.get("mode", "SIMPLE"),
        "initial_balance": metrics.get("initial_balance"),
        "monthly_reset_balance": metrics.get("initial_monthly_balance"),
        "final_balance": overall_balance,
        "final_equity": overall_balance,
        "overall_balance": overall_balance,
        "total_deposits": metrics.get("total_deposits"),
        "total_withdrawals": metrics.get("total_withdrawals"),
        "net_profit": metrics.get("net_profit"),
        "return_pct": metrics.get("total_return_pct"),
        "gross_profit": metrics.get("gross_profit"),
        "gross_loss": metrics.get("gross_loss"),
        "commission": metrics.get("total_commission"),
        "gst": metrics.get("total_gst", 0.0),
        "total_costs": metrics.get("total_costs", 0.0),
        "account_status": metrics.get("account_status", "COMPLETED"),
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
        "positive_months": sum(1 for row in monthly if float(row.get("net_pnl") or 0.0) > 0),
        "total_months": len(monthly),
        "monthly": monthly,
        "rules": {},
        "regime": manifest["fee_regime"]["profile"],
        "regime_label": block.get("label"),
        "exit_reasons": metrics.get("exit_reasons") or {},
        "long_trades": metrics.get("long_trades"),
        "short_trades": metrics.get("short_trades"),
        "costs": block.get("costs", {}),
        "split": block.get("split"),
    }


__all__ = ["build_summary"]
