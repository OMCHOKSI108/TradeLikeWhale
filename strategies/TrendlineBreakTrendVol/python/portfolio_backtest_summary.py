"""Portfolio-level summary metrics for the legacy multi-symbol run."""

from __future__ import annotations

from strategies.TrendlineBreakTrendVol.python import curves, streaks


def portfolio_summary(per_results: dict, combined_curve: list[dict], initial_balance: float) -> dict:
    all_trades = [(trade, symbol) for symbol, result in per_results.items() for trade in result.trades]
    all_trades.sort(key=lambda item: item[0].exit_time)
    net = [trade.net_pnl for trade, _ in all_trades]
    wins = [value for value in net if value > 0]
    losses = [value for value in net if value < 0]
    gross_profit = sum(wins)
    gross_loss = -sum(losses)
    final_balance = combined_curve[-1]["balance"] if combined_curve else initial_balance
    final_equity = combined_curve[-1]["equity"] if combined_curve else initial_balance
    _, dd, dd_pct, peak_time, trough_time = curves.drawdown(combined_curve)
    all_trade_objects = [trade for trade, _ in all_trades]
    losing = streaks.longest(all_trade_objects, True)
    winning = streaks.longest(all_trade_objects, False)
    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    for point in combined_curve:
        month = point["time"][:7]
        starts.setdefault(month, point["balance"])
        ends[month] = point["balance"]
    buckets: dict[str, dict] = {}
    for trade, _symbol in all_trades:
        bucket = buckets.setdefault(
            trade.exit_time[:7],
            {"net": 0.0, "wins": 0, "losses": 0, "trades": 0, "gross_profit": 0.0, "gross_loss": 0.0},
        )
        bucket["trades"] += 1
        bucket["net"] += trade.net_pnl
        if trade.net_pnl > 0:
            bucket["wins"] += 1
            bucket["gross_profit"] += trade.net_pnl
        elif trade.net_pnl < 0:
            bucket["losses"] += 1
            bucket["gross_loss"] += -trade.net_pnl
    monthly = []
    for month in sorted(set(starts) | set(buckets)):
        bucket = buckets.get(month, {"net": 0.0, "wins": 0, "losses": 0, "trades": 0, "gross_profit": 0.0, "gross_loss": 0.0})
        start, end = starts.get(month), ends.get(month)
        factor = bucket["gross_profit"] / bucket["gross_loss"] if bucket["gross_loss"] > 0 else bucket["gross_profit"]
        monthly.append(
            {
                "month": month, "start_balance": round(start, 4) if start else None,
                "end_balance": round(end, 4) if end else None, "net_pnl": round(bucket["net"], 4),
                "return_pct": round(100.0 * bucket["net"] / start, 4) if start else 0.0,
                "trades": bucket["trades"], "wins": bucket["wins"], "losses": bucket["losses"],
                "win_rate": round(100.0 * bucket["wins"] / bucket["trades"], 2) if bucket["trades"] else 0.0,
                "profit_factor": round(factor, 4),
            }
        )
    per_symbol = {}
    for symbol, result in per_results.items():
        trades = result.trades
        if not trades:
            per_symbol[symbol] = {"trades": 0, "note": "no trades"}
            continue
        values = [trade.net_pnl for trade in trades]
        symbol_wins = [value for value in values if value > 0]
        symbol_losses = [value for value in values if value < 0]
        symbol_profit = sum(symbol_wins)
        symbol_loss = -sum(symbol_losses)
        per_symbol[symbol] = {
            "trades": len(trades), "wins": len(symbol_wins), "losses": len(symbol_losses),
            "win_rate": round(100.0 * len(symbol_wins) / len(trades), 2),
            "profit_factor": round(symbol_profit / symbol_loss, 4) if symbol_loss else round(symbol_profit, 4),
            "net_pnl": round(sum(values), 2), "gross_profit": round(symbol_profit, 2),
            "gross_loss": round(symbol_loss, 2), "avg_win": round(symbol_profit / len(symbol_wins), 2) if symbol_wins else 0.0,
            "avg_loss": round(-symbol_loss / len(symbol_losses), 2) if symbol_losses else 0.0,
            "best_trade": round(max(values), 2), "worst_trade": round(min(values), 2),
            "total_r": round(sum(trade.r_multiple for trade in trades), 4),
            "data_start": result.data_start, "data_end": result.data_end,
            "skipped": len(result.skipped), "signals": result.signals,
        }
    bars_in_market = {symbol: result.signals.get("bars_in_market", 0) for symbol, result in per_results.items()}
    return {
        "mode": "portfolio_shared_balance", "preset": "trend_vol", "symbols": list(per_results),
        "initial_balance": initial_balance, "final_balance": round(final_balance, 4),
        "final_equity": round(final_equity, 4), "net_profit": round(final_balance - initial_balance, 4),
        "return_pct": round(100.0 * (final_balance / initial_balance - 1.0), 4),
        "gross_profit": round(gross_profit, 4), "gross_loss": round(gross_loss, 4),
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else 0.0,
        "total_trades": len(all_trades), "wins": len(wins), "losses": len(losses),
        "win_rate": round(100.0 * len(wins) / len(all_trades), 2) if all_trades else 0.0,
        "expectancy": round(sum(net) / len(net), 4) if net else 0.0,
        "avg_win": round(gross_profit / len(wins), 4) if wins else 0.0,
        "avg_loss": round(-gross_loss / len(losses), 4) if losses else 0.0,
        "best_trade": round(max(net), 4) if net else 0.0, "worst_trade": round(min(net), 4) if net else 0.0,
        "total_r": round(sum(trade.r_multiple for trade, _ in all_trades), 4),
        "max_drawdown": round(dd, 4), "max_drawdown_pct": round(dd_pct, 4),
        "max_drawdown_peak": peak_time, "max_drawdown_trough": trough_time,
        "max_losing_streak": len(losing), "max_losing_streak_pnl": round(sum(trade.net_pnl for trade in losing), 4),
        "max_winning_streak": len(winning), "sharpe": round(curves.sharpe(combined_curve, 252.0), 4),
        "positive_months": sum(1 for row in monthly if row["net_pnl"] > 0), "total_months": len(monthly),
        "monthly": monthly, "per_symbol": per_symbol, "bars_in_market_per_symbol": bars_in_market,
        "data_overlap_note": (
            "XAUUSD covers 2023-2026 (3 years). BTCUSD and ETHUSD data is only available "
            "2025-01-13 to 2026-01-13 (~1 year). Portfolio-level metrics cover each symbol's "
            "available range. The portfolio curve uses only the shared calendar window for concurrent months."
        ),
    }
