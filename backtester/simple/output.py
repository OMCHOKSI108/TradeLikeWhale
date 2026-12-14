"""Persist the deterministic artifact tree for a simple run."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backtester.simple.pdf_report import write_pdf_report
from backtester.simple.report import render_report, write_metrics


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


__all__ = ["write_run_artifacts"]
