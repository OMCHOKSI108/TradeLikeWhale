"""Deterministic comparison of Python and MT5 trade exports."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from backtester.parity_export import load_html_trade_export

PARITY_CONFIG = Path(__file__).with_name("parity.yaml")


def load_parity_config(path: str | Path = PARITY_CONFIG) -> dict[str, float | int]:
    """Load and validate the versioned Python/MT5 comparison tolerances."""
    value = yaml.safe_load(Path(path).read_text())
    if not isinstance(value, dict):
        raise ValueError("Parity configuration must be an object")
    required = {"max_time_bars", "bar_seconds", "price_ticks", "pnl_pct"}
    if set(value) != required:
        raise ValueError("Parity configuration has unexpected fields")
    result = {key: float(number) for key, number in value.items()}
    if any(number < 0 for number in result.values()):
        raise ValueError("Parity tolerances must be non-negative")
    return result


def load_trade_export(path: str | Path) -> list[dict[str, Any]]:
    """Load a local MT5 JSON or CSV export; never performs network I/O."""
    source = Path(path)
    if not source.is_file() or source.suffix.lower() not in {".json", ".csv", ".html", ".htm"}:
        raise ValueError("MT5 report must be an existing .json, .csv, or .html file")
    if source.suffix.lower() == ".json":
        value = json.loads(source.read_text())
        rows = value.get("trades", value) if isinstance(value, dict) else value
    elif source.suffix.lower() == ".csv":
        rows = pd.read_csv(source).to_dict(orient="records")
    else:
        return load_html_trade_export(source)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("MT5 report must contain a list of trade objects")
    return [dict(row) for row in rows]


def _time(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def compare_trades(
    python_trades: list[dict[str, Any]],
    mt5_trades: list[dict[str, Any]],
    *,
    max_time_bars: int | None = None,
    bar_seconds: int | None = None,
    tick_size: float = 0.01,
    pnl_tolerance: float | None = None,
) -> dict[str, Any]:
    """Match by side/time and classify parity using plan defaults.

    The result is data-only and never connects to a broker or changes a run.
    """
    configured = load_parity_config()
    max_time_bars = int(configured["max_time_bars"] if max_time_bars is None else max_time_bars)
    bar_seconds = int(configured["bar_seconds"] if bar_seconds is None else bar_seconds)
    price_ticks = configured["price_ticks"]
    pnl_tolerance = configured["pnl_pct"] / 100 if pnl_tolerance is None else pnl_tolerance
    available = list(enumerate(mt5_trades))
    matched: list[dict[str, Any]] = []
    unmatched_python = 0
    for python in python_trades:
        candidates = [
            (index, mt5)
            for index, mt5 in available
            if str(mt5.get("side")) == str(python.get("side"))
            and abs((_time(mt5["entry_time"]) - _time(python["entry_time"])).total_seconds())
            <= max_time_bars * bar_seconds
        ]
        if not candidates:
            unmatched_python += 1
            continue
        index, mt5 = min(
            candidates,
            key=lambda pair: abs(
                (_time(pair[1]["entry_time"]) - _time(python["entry_time"])).total_seconds()
            ),
        )
        available = [(candidate, trade) for candidate, trade in available if candidate != index]
        price_delta_ticks = (
            abs(float(mt5["entry_price"]) - float(python["entry_price"])) / tick_size
        )
        pnl_base = max(abs(float(python.get("net_pnl", 0.0))), 1.0)
        pnl_delta_pct = (
            abs(float(mt5.get("net_pnl", 0.0)) - float(python.get("net_pnl", 0.0))) / pnl_base
        )
        matched.append(
            {
                "side": python["side"],
                "entry_time": python["entry_time"],
                "price_delta_ticks": price_delta_ticks,
                "pnl_delta_pct": pnl_delta_pct,
            }
        )
    unmatched_mt5 = len(available)
    trade_delta_pct = abs(len(python_trades) - len(mt5_trades)) / max(len(python_trades), 1)
    hard_mismatch = any(
        row["price_delta_ticks"] > price_ticks or row["pnl_delta_pct"] > pnl_tolerance
        for row in matched
    )
    if hard_mismatch or (unmatched_python and unmatched_mt5):
        verdict = "FAIL"
    elif unmatched_python or unmatched_mt5 or trade_delta_pct > 0.02:
        verdict = "WARN"
    else:
        verdict = "PASS"
    return {
        "verdict": verdict,
        "python_trades": len(python_trades),
        "mt5_trades": len(mt5_trades),
        "matched_trades": len(matched),
        "unmatched_python": unmatched_python,
        "unmatched_mt5": unmatched_mt5,
        "trade_count_delta_pct": trade_delta_pct * 100,
        "matched": matched,
        "tolerances": {
            "max_time_bars": max_time_bars,
            "price_ticks": price_ticks,
            "pnl_pct": pnl_tolerance * 100,
        },
    }
