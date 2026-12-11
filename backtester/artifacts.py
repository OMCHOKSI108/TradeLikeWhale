"""Pure stored-run artifact value formatting helpers."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SAFE_ID = re.compile(r"[^A-Za-z0-9_.-]+")


def strategy_source_path(strategy: str) -> str | None:
    """Resolve the source path declared by a strategy YAML document."""
    if strategy == "custom":
        return None
    try:
        from strategies.registry import spec

        return str(Path("strategies") / strategy / spec(strategy)["implementation"])
    except (ImportError, KeyError, TypeError, ValueError):
        return str(Path("strategies") / strategy / "implementation.py")


def safe_run_id(identifier: Any) -> str:
    cleaned = SAFE_ID.sub("_", str(identifier)).strip("._")
    return (cleaned or "run")[:80]


def bucket(trades, key: Callable[[Any], str]) -> list[dict]:
    rows: dict[str, dict] = {}
    for trade in trades:
        entry = rows.setdefault(key(trade), {"net": 0.0, "trades": 0, "wins": 0})
        entry["net"] += float(trade.net_pnl)
        entry["trades"] += 1
        entry["wins"] += int(trade.net_pnl > 0)
    return [
        {
            "key": name,
            "net_pnl": round(entry["net"], 2),
            "trades": entry["trades"],
            "wins": entry["wins"],
            "losses": entry["trades"] - entry["wins"],
            "win_rate": round(100.0 * entry["wins"] / entry["trades"], 2),
            "avg_pnl": round(entry["net"] / entry["trades"], 2),
        }
        for name, entry in sorted(rows.items())
    ]


def equity_series(curve: list[dict], limit: int = 1200) -> list[dict]:
    points = curve if len(curve) <= limit else curve[:: max(1, len(curve) // limit)]
    if points and points[-1] is not curve[-1]:
        points = [*points, curve[-1]]
    peak = 0.0
    out = []
    for point in points:
        equity = point["equity"]
        peak = max(peak, equity)
        out.append(
            {
                "time": point["time"],
                "balance": round(point["balance"], 2),
                "equity": round(equity, 2),
                "drawdown_pct": round(100.0 * (equity - peak) / peak, 3) if peak else 0.0,
            }
        )
    return out


def extremes(trades) -> dict:
    if not trades:
        return {}
    best = max(trades, key=lambda t: t.net_pnl)
    worst = min(trades, key=lambda t: t.net_pnl)
    best_r = max(trades, key=lambda t: t.r_multiple)
    worst_r = min(trades, key=lambda t: t.r_multiple)
    return {
        "best_trade": asdict(best),
        "worst_trade": asdict(worst),
        "best_r": asdict(best_r),
        "worst_r": asdict(worst_r),
        "max_win": round(best.net_pnl, 2),
        "max_loss": round(worst.net_pnl, 2),
    }


def metrics(summary: dict) -> dict:
    keys = (
        "net_profit",
        "return_pct",
        "profit_factor",
        "max_drawdown",
        "max_drawdown_pct",
        "total_trades",
        "win_rate",
        "expectancy",
        "total_r",
        "sharpe",
        "exposure_pct",
        "positive_months",
        "total_months",
        "max_losing_streak",
        "best_trade",
        "worst_trade",
    )
    return {key: summary.get(key) for key in keys}


def plain(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, np.ndarray):
        return [plain(item) for item in value.tolist()]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(plain(value), allow_nan=False, indent=2))
    temporary.replace(path)
