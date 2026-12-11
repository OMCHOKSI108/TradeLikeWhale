"""Stored backtest and dataset access without HTTP concerns."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from research.backtesting.contract_specs import SYMBOL_SPECS

RUN_FILES = {
    "manifest.json",
    "summary.json",
    "detail.json",
    "trades.csv",
    "equity.csv",
    "job.json",
    "reproduce.sh",
}
RUN_ID = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$"
ENGINE_ROOTS = (("trendline", "BACKTEST_DIR"), ("pdhl", "PDHL_BACKTEST_DIR"))


class RunNotFound(ValueError):
    """Raised when a stored run or file is not a safe, existing artifact."""


class ReportNotFound(ValueError):
    """Raised when a stored report is not a safe, existing artifact."""


def report_file(name: str) -> Path:
    root = Path(os.getenv("REPORTS_DIR", "reports")).resolve()
    path = (root / name).resolve()
    if path.parent != root or path.suffix not in {".json", ".csv", ".md"} or not path.is_file():
        raise ReportNotFound("Report not found")
    return path


def runs_roots() -> list[Path]:
    reports = Path(os.getenv("REPORTS_DIR", "reports"))
    return [Path(os.getenv(variable, reports / folder)) for folder, variable in ENGINE_ROOTS]


def read_json(path: Path) -> dict[str, Any]:
    with path.open() as handle:
        return json.load(handle)


def run_directory(run_id: str) -> Path:
    if not re.fullmatch(RUN_ID, run_id):
        raise RunNotFound("Run not found")
    for candidate in runs_roots():
        root = candidate.resolve()
        directory = (root / run_id).resolve()
        if directory.parent == root and directory.is_dir():
            return directory
    raise RunNotFound("Run not found")


def list_reports() -> list[dict[str, Any]]:
    root = Path(os.getenv("REPORTS_DIR", "reports"))
    return [
        {"name": path.name, "bytes": path.stat().st_size}
        for path in sorted(root.glob("*"))
        if path.is_file() and path.suffix in {".json", ".csv", ".md"}
    ]


def list_runs() -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for root in runs_roots():
        for manifest in sorted(root.glob("*/manifest.json")):
            try:
                runs.append(read_json(manifest))
            except (OSError, ValueError):
                continue
    return sorted(runs, key=lambda item: item.get("created_at") or "", reverse=True)


def list_datasets() -> list[dict[str, Any]]:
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
