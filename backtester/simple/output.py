"""Persist the deterministic artifact tree for a simple run."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from backtester.simple.pdf_report import write_pdf_report
from backtester.simple.report import render_report, write_metrics


def _artifact_slug(value: str) -> str:
    """Return a stable, filesystem-safe lower-case artifact component."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", str(value).strip()).strip("_").lower()
    if not slug:
        raise ValueError("artifact path components must not be empty")
    return slug


def canonical_trades_path(
    output_root: Path,
    *,
    strategy: str,
    symbol: str,
    timeframe: str,
    profile: str,
    profile_count: int,
    mode: str | None = None,
) -> Path:
    """Return the bundle-level trade CSV path for a completed backtest.

    A single execution profile gets ``<strategy>_<symbol>_<timeframe>[_<mode>].csv``,
    for example ``luxalgo_xautusd_15min_advanced.csv``.
    When ``broker=both`` is used, the profile suffix is mandatory so MT5 and
    Delta exports cannot silently overwrite each other. Run-ID directories
    remain the immutable/reproducible artifact record.
    """
    if profile_count < 1:
        raise ValueError("profile_count must be positive")
    stem = f"{_artifact_slug(strategy)}_{_artifact_slug(symbol)}_{_artifact_slug(timeframe)}"
    if mode:
        stem = f"{stem}_{_artifact_slug(mode)}"
    if profile_count > 1:
        stem = f"{stem}_{_artifact_slug(profile)}"
    return Path(output_root) / strategy / "trades" / f"{stem}.csv"


def write_run_artifacts(
    directory: Path,
    *,
    record: dict[str, Any],
    run_id: str,
    request: Any,
    series: Any,
    parameters: dict[str, Any],
    blocks: list[dict[str, Any]],
) -> None:
    write_metrics(
        {
            "manifest": record,
            "regimes": {
                block["profile"]: {
                    "key": block["key"],
                    "label": block["label"],
                    "costs": block["costs"],
                    "metrics": block["metrics"],
                    "split": block["split"],
                    "signals": block["signals"],
                    "rejected_orders": block["rejections"],
                }
                for block in blocks
            },
        },
        directory / "metrics.json",
    )
    (directory / "run_manifest.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n"
    )
    (directory / "report.md").write_text(
        render_report(
            run_id=run_id,
            request=request,
            series=series,
            parameters=parameters,
            blocks=blocks,
        )
    )
    write_pdf_report(
        directory / "report.pdf",
        run_id=run_id,
        request=request,
        series=series,
        blocks=blocks,
    )


__all__ = ["canonical_trades_path", "write_run_artifacts"]
