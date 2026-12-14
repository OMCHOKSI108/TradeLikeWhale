"""Discover strategy-owned backtest artifacts without reading trade rows.

The runner writes one directory per run under
``strategies/<strategy>/trades/`` with two fee regimes (``mt5`` and ``delta``),
a ``run_manifest.json`` and a ``metrics.json``. This module finds those
directories and the files a run may serve; manifest/detail shaping lives in
sibling modules.

Nothing here invents a number: if a file is missing the run is skipped.
"""

from __future__ import annotations

import csv
import json
import os
from functools import lru_cache
from io import StringIO
from pathlib import Path
from typing import Any

from backend.services.advanced_backtest_adapter import advanced_equity_filename, is_advanced_run

RUN_PREFIX = "simple-"
PROFILES = ("mt5", "delta")


class SimpleRunNotFound(ValueError):
    """Raised when a simple run or one of its files is not a safe artefact."""


def strategy_root() -> Path:
    """Return the canonical strategy tree, with a legacy test override."""
    return Path(os.getenv("STRATEGIES_DIR", os.getenv("SIMPLE_BACKTEST_DIR", "strategies")))


def simple_root() -> Path:
    """Compatibility alias for callers that still use the old function name."""
    return strategy_root()


@lru_cache(maxsize=128)
def _cached_json(path: str, modified: int, size: int) -> dict[str, Any]:
    del modified, size  # cache key only
    with Path(path).open() as handle:
        return json.load(handle)


def _read_json(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return _cached_json(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


def run_directories() -> list[Path]:
    root = strategy_root()
    if not root.is_dir():
        return []
    return sorted(path.parent for path in root.rglob("metrics.json"))


def load(directory: Path) -> dict[str, Any] | None:
    metrics_path = directory / "metrics.json"
    manifest_path = directory / "run_manifest.json"
    if not metrics_path.is_file() or not manifest_path.is_file():
        return None
    try:
        record = _read_json(manifest_path)
        document = _read_json(metrics_path)
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or not isinstance(document, dict):
        return None
    return {"directory": directory, "record": record, "metrics": document}


def logical_id(run_id: str, profile: str) -> str:
    return f"{RUN_PREFIX}{run_id}-{profile}"


def _parse_id(run_id: str) -> tuple[str, str] | None:
    if not run_id.startswith(RUN_PREFIX):
        return None
    body = run_id[len(RUN_PREFIX) :]
    for profile in PROFILES:
        suffix = f"-{profile}"
        if body.endswith(suffix) and body[: -len(suffix)]:
            return body[: -len(suffix)], profile
    return None


def is_simple_run(run_id: str) -> bool:
    return _parse_id(run_id) is not None


def locate(run_id: str) -> tuple[Path, str, dict[str, Any]] | None:
    parsed = _parse_id(run_id)
    if parsed is None:
        return None
    target, profile = parsed
    for directory in run_directories():
        loaded = load(directory)
        if loaded and loaded["record"].get("run_id") == target:
            return directory, profile, loaded
    return None


def trades_name(symbol: str, timeframe: str, profile: str, *, advanced: bool = False) -> str:
    suffix = "_advanced" if advanced else ""
    return f"trades_{symbol}_{timeframe}_{profile}{suffix}.csv"


def equity_name(loaded: dict[str, Any], profile: str) -> str:
    if is_advanced_run(loaded):
        return advanced_equity_filename(loaded, profile)
    return f"equity_curve_{profile}.csv"


def simple_run_file(run_id: str, name: str) -> Path:
    found = locate(run_id)
    if found is None:
        raise SimpleRunNotFound("File not found")
    directory, profile, loaded = found
    record = loaded["record"]
    symbol = str(record.get("symbol") or "")
    timeframe = str(record.get("timeframe") or "")
    allowed = {
        "manifest.json": "run_manifest.json",
        "metrics.json": "metrics.json",
        "report.md": "report.md",
        "report.pdf": "report.pdf",
        "trades.csv": trades_name(symbol, timeframe, profile, advanced=is_advanced_run(loaded)),
        "equity.csv": equity_name(loaded, profile),
    }
    if name not in allowed:
        raise SimpleRunNotFound("File not found")
    path = (directory / allowed[name]).resolve()
    if path.parent != directory.resolve() or not path.is_file():
        raise SimpleRunNotFound("File not found")
    return path


def filtered_trades_csv(run_id: str, *, start: str | None = None, end: str | None = None) -> str:
    path = simple_run_file(run_id, "trades.csv")
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return ""
        output = StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=reader.fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in reader:
            day = str(row.get("exit_time") or row.get("entry_time") or "")[:10]
            if day and (not start or day >= start) and (not end or day <= end):
                writer.writerow(row)
    return output.getvalue()


__all__ = [
    "PROFILES",
    "SimpleRunNotFound",
    "equity_name",
    "is_simple_run",
    "load",
    "locate",
    "logical_id",
    "run_directories",
    "simple_root",
    "strategy_root",
    "simple_run_file",
    "filtered_trades_csv",
    "trades_name",
]
