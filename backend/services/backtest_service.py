"""Stored backtest and dataset access without HTTP concerns."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from backend.services.backtest_filters import matches_run
from backend.services.simple_backtest_service import (
    SimpleRunNotFound,
    filtered_trades_csv,
    is_simple_run,
    list_simple_runs,
    simple_detail,
    simple_run_file,
)

RUN_FILES = {
    "manifest.json",
    "summary.json",
    "detail.json",
    "trades.csv",
    "equity.csv",
    "job.json",
    "reproduce.sh",
    "report.md",
    "metrics.json",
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


def list_runs(
    strategy: str | None = None,
    *,
    symbol: str | None = None,
    timeframe: str | None = None,
    engine: str | None = None,
    start: str | None = None,
    end: str | None = None,
) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for root in runs_roots():
        for manifest in sorted(root.glob("*/manifest.json")):
            try:
                run = read_json(manifest)
                if matches_run(
                    run,
                    strategy=strategy,
                    symbol=symbol,
                    timeframe=timeframe,
                    engine=engine,
                    start=start,
                    end=end,
                ):
                    runs.append(run)
            except (OSError, ValueError):
                continue
    runs.extend(
        list_simple_runs(
            strategy,
            symbol=symbol,
            timeframe=timeframe,
            engine=engine,
            start=start,
            end=end,
        )
    )
    return sorted(
        runs,
        key=lambda item: (str(item.get("created_at") or ""), str(item.get("id") or "")),
        reverse=True,
    )


def run_detail(
    run_id: str,
    *,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """Return the stored detail payload for either engine family."""
    if is_simple_run(run_id):
        try:
            return simple_detail(run_id, start=start, end=end)
        except SimpleRunNotFound as error:
            raise RunNotFound("Run not found") from error
    directory = run_directory(run_id)
    detail = directory / "detail.json"
    if detail.is_file():
        return read_json(detail)
    manifest = directory / "manifest.json"
    if not manifest.is_file():
        raise RunNotFound("Run not found")
    return {"manifest": read_json(manifest)}


def run_file(run_id: str, name: str) -> Path:
    """Resolve a named artefact, mapping logical names for simple runs."""
    if is_simple_run(run_id):
        try:
            return simple_run_file(run_id, name)
        except SimpleRunNotFound as error:
            raise RunNotFound("File not found") from error
    if name not in RUN_FILES:
        raise RunNotFound("File not found")
    directory = run_directory(run_id)
    path = directory / name
    if not path.is_file():
        raise RunNotFound("File not found")
    return path


def filtered_trade_csv(run_id: str, *, start: str | None, end: str | None) -> str:
    if not is_simple_run(run_id):
        raise RunNotFound("File not found")
    try:
        return filtered_trades_csv(run_id, start=start, end=end)
    except SimpleRunNotFound as error:
        raise RunNotFound("File not found") from error
