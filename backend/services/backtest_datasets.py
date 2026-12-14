"""Historical dataset discovery for the research/backtest API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from backtester.contract_specs import SYMBOL_SPECS


def list_datasets() -> list[dict[str, Any]]:
    """List available CSV datasets and supported derived timeframes."""
    root = Path(os.getenv("DATA_DIR", "data"))
    found: dict[tuple[str, str], dict[str, Any]] = {}
    for folder in sorted(root.glob("*_time")):
        timeframe = folder.name[: -len("_time")]
        suffix = f"_{timeframe}"
        for path in sorted(folder.glob("*.csv")):
            symbol = path.stem[: -len(suffix)] if path.stem.endswith(suffix) else path.stem
            if symbol not in SYMBOL_SPECS and f"{symbol}#" in SYMBOL_SPECS:
                symbol = f"{symbol}#"
            key = (symbol.rstrip("#"), timeframe)
            spec = SYMBOL_SPECS.get(symbol.rstrip("#"))
            if key in found and symbol.endswith("#"):
                continue
            found[key] = {
                "symbol": symbol,
                "timeframe": timeframe,
                "bytes": path.stat().st_size,
                "supported": spec is not None,
                "ask_source": spec["ask_source"] if spec else None,
            }
    datasets = [found[key] for key in sorted(found)]
    present = {(row["symbol"].rstrip("#"), row["timeframe"]) for row in datasets}
    for row in list(datasets):
        if row["timeframe"] != "15min" or not row["supported"]:
            continue
        for timeframe in ("30min", "1hr", "4hr"):
            if (row["symbol"].rstrip("#"), timeframe) in present:
                continue
            datasets.append({**row, "timeframe": timeframe, "derived_from": "15min"})
            present.add((row["symbol"].rstrip("#"), timeframe))
    return sorted(datasets, key=lambda row: (row["symbol"], row["timeframe"]))


__all__ = ["list_datasets"]
