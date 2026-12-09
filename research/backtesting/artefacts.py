"""Shared writer for stored backtest runs.

Every strategy engine writes the same seven files, so the dashboard can open any
run the same way:

    manifest.json    identity, window, costs, headline metrics
    summary.json     full statistics table, monthly rows, streaks
    detail.json      summary + sampled equity + year/day buckets + extremes + trades
    trades.csv       every trade
    equity.csv       per-bar balance/equity
    job.json         the submitted payload and every resolved parameter
    reproduce.sh     the exact CLI command that regenerates the run

Nothing in here computes a number: it only formats values a completed simulation
already produced. If a value is missing it is written as null rather than being
filled in with a guess.
"""

import json
import math
import re
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SAFE_ID = re.compile(r"[^A-Za-z0-9_.-]+")

FILES = {
    "manifest": "manifest.json",
    "summary": "summary.json",
    "detail": "detail.json",
    "trades": "trades.csv",
    "equity": "equity.csv",
    "config": "job.json",
    "reproduce": "reproduce.sh",
}


def safe_run_id(identifier: Any) -> str:
    cleaned = SAFE_ID.sub("_", str(identifier)).strip("._")
    return (cleaned or "run")[:80]


def bucket(trades, key: Callable[[Any], str]) -> list[dict]:
    """Net PnL / counts grouped by an arbitrary key (day, month, year)."""
    rows: dict[str, dict] = {}
    for trade in trades:
        entry = rows.setdefault(key(trade), {"net": 0.0, "trades": 0, "wins": 0})
        entry["net"] += float(trade.net_pnl)
        entry["trades"] += 1
        entry["wins"] += int(trade.net_pnl > 0)
    out = []
    for name in sorted(rows):
        entry = rows[name]
        n = entry["trades"]
        out.append(
            {
                "key": name,
                "net_pnl": round(entry["net"], 2),
                "trades": n,
                "wins": entry["wins"],
                "losses": n - entry["wins"],
                "win_rate": round(100.0 * entry["wins"] / n, 2) if n else 0.0,
                "avg_pnl": round(entry["net"] / n, 2) if n else 0.0,
            }
        )
    return out


def equity_series(curve: list[dict], limit: int = 1200) -> list[dict]:
    """Down-sample the per-bar curve for the chart, keeping the first/last bars."""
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
    """Recursively convert numpy/pandas scalars so ``json`` accepts them."""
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


def _costs(params, spread_note: str) -> dict:
    return {
        "slippage_points": params.slippage_points,
        "commission_per_lot": params.commission_per_lot,
        "spread": spread_note,
        "contract_size": params.contract_size,
        "point": params.point,
    }


def store_run(
    *,
    directory: Path,
    run_id: str,
    engine: str,
    strategy: str,
    preset: str,
    payload: dict,
    params,
    summary: dict,
    result,
    data_path: Path,
    reproduce: str,
    spread_note: str,
) -> dict:
    """Write the seven stored-run files and return the worker result payload."""
    trades = result.trades
    detail = {
        "manifest": {},
        "summary": summary,
        "equity": equity_series(result.equity_curve),
        "yearly": bucket(trades, lambda t: t.exit_time[:4]),
        "daily": bucket(trades, lambda t: t.exit_time[:10]),
        "extremes": extremes(trades),
        "trades": [asdict(trade) for trade in trades],
    }
    manifest = {
        "id": run_id,
        "engine": engine,
        "strategy": strategy,
        "preset": preset,
        "symbol": payload["symbol"],
        "timeframe": payload.get("timeframe", "15min"),
        "start": payload.get("start"),
        "end": payload.get("end"),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "window": {
            "start": summary["data_start"],
            "end": summary["data_end"],
            "rows": summary["rows"],
        },
        "metrics": metrics(summary),
        "costs": _costs(params, spread_note),
        "files": dict(FILES),
    }
    detail["manifest"] = manifest

    write_json(directory / "manifest.json", manifest)
    write_json(directory / "summary.json", summary)
    write_json(directory / "detail.json", detail)
    write_json(
        directory / "job.json",
        {"payload": payload, "params": asdict(params), "data_file": str(data_path)},
    )
    pd.DataFrame([asdict(trade) for trade in trades]).to_csv(directory / "trades.csv", index=False)
    pd.DataFrame(result.equity_curve).to_csv(directory / "equity.csv", index=False)
    script = directory / "reproduce.sh"
    script.write_text(reproduce)
    script.chmod(0o755)

    return {
        "kind": engine,
        "run_id": run_id,
        "report": f"{run_id}/manifest.json",
        "metrics": manifest["metrics"],
    }
