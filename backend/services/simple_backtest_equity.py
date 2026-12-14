"""Sample a stored equity curve for the dashboard detail payload.

Kept separate from ``simple_backtest_detail`` so that module stays small and the
downsampling rule is testable on its own.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

EQUITY_POINTS = 1500


def equity_series(path: Path, initial_balance: float) -> tuple[list[dict[str, Any]], float, float]:
    """Return sampled points, absolute drawdown and percentage drawdown."""
    if not path.is_file():
        return [], 0.0, 0.0
    rows: list[dict[str, Any]] = []
    peak = initial_balance
    abs_drawdown = 0.0
    pct_drawdown = 0.0
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                balance = float(row.get("balance") or 0.0)
                equity = float(row.get("equity") or balance)
            except ValueError:
                continue
            raw_dd = row.get("drawdown")
            if raw_dd not in (None, ""):
                pct = -abs(float(raw_dd)) * 100.0
                abs_drawdown = min(abs_drawdown, -abs(float(raw_dd)) * initial_balance)
            else:
                peak = max(peak, equity)
                abs_drawdown = min(abs_drawdown, equity - peak)
                pct = (equity - peak) / peak * 100.0 if peak else 0.0
            pct_drawdown = min(pct_drawdown, pct)
            point: dict[str, Any] = {
                "time": row.get("time"),
                "balance": round(balance, 8),
                "equity": round(equity, 8),
                "drawdown_pct": round(pct, 8),
            }
            if row.get("month"):
                point["month"] = row["month"]
            rows.append(point)
    if len(rows) > EQUITY_POINTS:
        step = len(rows) / (EQUITY_POINTS - 1)
        sampled = [
            rows[min(int(index * step), len(rows) - 1)] for index in range(EQUITY_POINTS - 1)
        ]
        rows = [*sampled, rows[-1]]
    return rows, abs_drawdown, pct_drawdown


__all__ = ["EQUITY_POINTS", "equity_series"]
