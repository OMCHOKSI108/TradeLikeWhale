"""Strategy documents, linked sources, and stored backtest metadata."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from backend.services.simple_backtest_service import list_simple_runs
from backend.shared.persistence.state import read_state
from strategies.registry import ROOT, load, names, spec


def source_files(name: str) -> list[dict[str, str]]:
    """Return only source files explicitly linked to a strategy bundle."""
    directory = ROOT / name
    files: list[dict[str, str]] = []

    def add(kind: str, path: Path) -> None:
        if path.is_file():
            files.append({"kind": kind, "path": path.relative_to(ROOT.parent).as_posix()})

    for kind, filename in (
        ("documentation", "strategy.md"),
        ("configuration", "default.json"),
        ("schema", "schema.json"),
    ):
        add(kind, directory / filename)
    metadata = spec(name)
    add("python", directory / metadata["implementation"])
    for kind, relative in (
        ("pine", metadata["artifacts"].get("pinescript")),
        ("mql5", metadata["artifacts"].get("mql5")),
    ):
        if relative:
            add(kind, directory / relative)
    for path in sorted(directory.glob("*.mq5")):
        add("mql5", path)
    return files


def read_source(name: str, filename: str) -> str:
    """Read a source file only when the strategy manifest links it."""
    allowed = {item["path"] for item in source_files(name)}
    if filename not in allowed:
        raise ValueError("Source file is not linked to this strategy")
    path = ROOT.parent / filename
    if not path.is_file():
        raise ValueError("Source file not found")
    return path.read_text()


def load_strategy(name: str) -> dict[str, Any]:
    """Load a validated strategy and apply persisted dashboard state."""
    original = load(name)
    document = read_state(f"strategy:{name}", original)
    return {**document, "strategy_spec": spec(name)}


def backtest_runs(name: str) -> list[dict[str, Any]]:
    """Read actual stored simulation artifacts without synthesizing metrics."""
    reports = Path(os.getenv("REPORTS_DIR", "reports"))
    roots = [
        Path(os.getenv("BACKTEST_DIR", reports / "trendline")),
        Path(os.getenv("PDHL_BACKTEST_DIR", reports / "pdhl")),
    ]
    runs: list[dict[str, Any]] = []
    for root in roots:
        for manifest_path in root.glob("*/manifest.json"):
            try:
                manifest = json.loads(manifest_path.read_text())
            except (OSError, ValueError):
                continue
            if (
                name == "TrendlineBreakTrendVol" and manifest.get("engine") == "trendline"
            ) or manifest.get("strategy") == name:
                runs.append(manifest)
    for report_path in reports.glob("*.json"):
        try:
            report = json.loads(report_path.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(report, dict):
            continue
        if (
            report.get("engine") not in {"research.backtesting.workflow", "backtester"}
            or report.get("strategy") != name
        ):
            continue
        data = report.get("data", {})
        runs.append(
            {
                "id": report_path.stem,
                "engine": "workflow",
                "strategy": name,
                "preset": name,
                "symbol": report.get("symbol"),
                "timeframe": report.get("timeframe"),
                "start": data.get("start"),
                "end": data.get("end"),
                "created_at": report_path.stat().st_mtime,
                "window": {
                    "start": data.get("start"),
                    "end": data.get("end"),
                    "rows": data.get("rows"),
                },
                "metrics": report.get("metrics", {}),
                "costs": report.get("assumptions", {}),
                "files": {},
            }
        )
    runs.extend(list_simple_runs(name))
    return sorted(
        runs,
        key=lambda item: (str(item.get("created_at") or ""), str(item.get("id") or "")),
        reverse=True,
    )


def enriched(name: str) -> dict[str, Any]:
    document = load_strategy(name)
    runs = backtest_runs(name)
    symbols = document.get("symbols", {})
    covered = {(run.get("symbol", "").rstrip("#"), run.get("timeframe")) for run in runs}
    required = {
        (symbol.rstrip("#"), entry.get("timeframe", "15min"))
        for symbol, entry in symbols.items()
        if entry.get("enabled", True)
    }
    return {
        **document,
        "source_files": source_files(name),
        "backtests": {
            "status": "verified" if required and required.issubset(covered) else "needs_run",
            "required": [
                {"symbol": symbol, "timeframe": timeframe} for symbol, timeframe in sorted(required)
            ],
            "runs": runs,
        },
    }


__all__ = ["backtest_runs", "enriched", "load_strategy", "names", "read_source", "source_files"]
