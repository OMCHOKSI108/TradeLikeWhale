"""Monthly reporting for shared-equity portfolio simulations."""

from __future__ import annotations


def monthly_rows(curve: list[dict], trades: list, skipped: list[dict]) -> list[dict]:
    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    eq_trough: dict[str, float] = {}
    eq_peak: dict[str, float] = {}
    for point in curve:
        month = point["time"][:7]
        starts.setdefault(month, point["balance"])
        ends[month] = point["balance"]
        running_peak = max(eq_peak.get(month, point["equity"]), point["equity"])
        eq_peak[month] = running_peak
        if running_peak > 0:
            depth = 100.0 * (point["equity"] / running_peak - 1.0)
            eq_trough[month] = min(eq_trough.get(month, 0.0), depth)
    trade_months: dict[str, list] = {}
    for trade in trades:
        trade_months.setdefault(trade.exit_time[:7], []).append(trade)
    skip_months: dict[str, dict[str, int]] = {}
    for row in skipped:
        bucket = skip_months.setdefault(row["time"][:7], {})
        bucket[row["reason"]] = bucket.get(row["reason"], 0) + 1
    rows = []
    for month in sorted(starts):
        legs = trade_months.get(month, [])
        entries = [trade for trade in legs if trade.exit_reason != "PARTIAL"]
        wins = [trade for trade in entries if trade.net_pnl > 0]
        losses = [trade for trade in entries if trade.net_pnl < 0]
        gross_profit = sum(trade.net_pnl for trade in wins)
        gross_loss = -sum(trade.net_pnl for trade in losses)
        start, end = starts[month], ends[month]
        rows.append(
            {
                "month": month, "start_balance": round(start, 4), "end_balance": round(end, 4),
                "net_pnl": round(end - start, 4),
                "return_pct": round(100.0 * (end / start - 1.0), 4) if start else 0.0,
                "trades": len(entries), "partial_legs": len(legs) - len(entries),
                "wins": len(wins), "losses": len(losses),
                "win_rate": round(100.0 * len(wins) / len(entries), 2) if entries else 0.0,
                "profit_factor": round(gross_profit / gross_loss, 4)
                if gross_loss else (round(gross_profit, 4) if gross_profit else 0.0),
                "max_intramonth_dd_pct": round(eq_trough.get(month, 0.0), 4),
                "skipped": skip_months.get(month, {}),
            }
        )
    return rows
