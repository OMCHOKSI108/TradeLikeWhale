"""Public facade for reading simple-backtester artefacts."""

from __future__ import annotations

from backend.services.simple_backtest_artifacts import (
    PROFILES,
    SimpleRunNotFound,
    filtered_trades_csv,
    is_simple_run,
    simple_root,
    simple_run_file,
)
from backend.services.simple_backtest_detail import simple_detail
from backend.services.simple_backtest_manifest import list_simple_runs, manifest_for

__all__ = [
    "PROFILES",
    "SimpleRunNotFound",
    "is_simple_run",
    "list_simple_runs",
    "manifest_for",
    "simple_detail",
    "filtered_trades_csv",
    "simple_root",
    "simple_run_file",
]
