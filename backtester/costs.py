"""Validated broker cost profiles for simulation-only backtests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).with_name("costs.yaml")
FIELDS = {
    "spread_bps",
    "slippage_bps",
    "commission_per_lot",
    "funding_per_lot_per_day",
    "maker_fee_rate",
    "taker_fee_rate",
    "gst_rate",
}


def load_cost_profile(name: str, path: str | Path = ROOT) -> dict[str, float]:
    profiles = yaml.safe_load(Path(path).read_text())
    if not isinstance(profiles, dict) or name not in profiles:
        raise ValueError(f"Unknown cost profile: {name}")
    values: Any = profiles[name]
    if not isinstance(values, dict) or set(values) - FIELDS:
        raise ValueError(f"Invalid cost profile: {name}")
    result = {field: float(values.get(field, 0.0)) for field in FIELDS}
    if any(value < 0 for field, value in result.items() if field != "funding_per_lot_per_day"):
        raise ValueError(f"Cost profile values must be non-negative: {name}")
    return result
