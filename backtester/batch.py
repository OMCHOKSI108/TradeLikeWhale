"""Batch backtest report layout and deterministic summary rendering."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backtester.data import DataUnavailable
from backtester.engine import run
from backtester.report import build_manifest, build_report, normalize, write_reports
from strategies.registry import spec

ENGINE_VERSION = "2.0.0"


def compatibility_parity(strategy: str) -> dict[str, str]:
    """Classify parity based on the strategy's declared authoritative artifacts."""
    artifacts = spec(strategy).get("artifacts", {})
    if artifacts.get("pinescript") is None and artifacts.get("mql5") is None:
        return {"verdict": "N/A", "reason": "No authoritative Pine or MQL5 source declared"}
    return {"verdict": "WARN", "reason": "MT5 export not supplied"}


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() or "unknown"


def render_summary(strategy: str, reports: list[dict[str, Any]]) -> str:
    rows = sorted(reports, key=lambda row: (str(row["symbol"]), str(row["timeframe"])))
    lines = [
        f"# Backtest summary: {strategy}",
        "",
        "| Symbol | Timeframe | Net profit | Trades | Parity | Report |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        metrics = row.get("metrics", {})
        parity = row.get("parity", {})
        report = str(row.get("markdown", ""))
        report_name = Path(report).stem
        lines.append(
            f"| {row['symbol']} | {row['timeframe']} | "
            f"{metrics.get('net_profit', '')} | {metrics.get('total_trades', '')} | "
            f"{parity.get('verdict', 'WARN')} | [{report_name}]({report}) |"
        )
    lines.extend(
        [
            "",
            "## Best timeframe by symbol",
            "",
            "| Symbol | Timeframe | Net profit |",
            "| --- | --- | ---: |",
        ]
    )
    best: dict[str, dict[str, Any]] = {}
    for row in rows:
        symbol = str(row["symbol"])
        if symbol not in best or float(row.get("metrics", {}).get("net_profit", 0.0)) > float(
            best[symbol].get("metrics", {}).get("net_profit", 0.0)
        ):
            best[symbol] = row
    for symbol in sorted(best):
        row = best[symbol]
        lines.append(
            f"| {symbol} | {row['timeframe']} | {row.get('metrics', {}).get('net_profit', '')} |"
        )
    return "\n".join(lines) + "\n"


def write_summary(
    root: str | Path,
    strategy: str,
    reports: list[dict[str, Any]],
    run_manifest: dict[str, Any],
) -> dict[str, str]:
    directory = Path(root)
    directory.mkdir(parents=True, exist_ok=True)
    summary = directory / "SUMMARY.md"
    manifest = directory / "run.json"
    manifest_value = {
        **run_manifest,
        "engine_version": ENGINE_VERSION,
        "git_commit": _git_commit(),
        "strategy": strategy,
        "runs": [
            {
                **build_manifest(report),
                "symbol": report.get("symbol"),
                "timeframe": report.get("timeframe"),
                "markdown": report.get("markdown"),
                "parity": report.get("parity"),
            }
            for report in reports
        ],
    }
    summary.write_text(render_summary(strategy, reports))
    temporary = manifest.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(manifest_value, indent=2, sort_keys=True) + "\n")
    temporary.replace(manifest)
    return {"summary": str(summary), "manifest": str(manifest)}


def run_all(args: Any, configs: list[Any], errors: list[str]) -> list[str]:
    """Execute a verified matrix and optionally write strategy-local artifacts."""
    batch_reports: dict[str, list[dict[str, Any]]] = {}
    run_id = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
    for config in configs:
        try:
            result = run(config)
            calendar = args.calendar or (
                "crypto" if config.symbol.startswith(("BTC", "ETH")) else "fx"
            )
            parity = compatibility_parity(str(config.strategy))
            output_dir = (
                Path(args.output or "strategies") / str(config.strategy) / "backtests" / run_id
            )
            paths = (
                None
                if args.no_write
                else write_reports(
                    result,
                    calendar,
                    name=f"{config.symbol}_{config.timeframe}",
                    output_dir=output_dir,
                    parity=parity,
                    fee_regimes=True,
                )
            )
            report = normalize(build_report(result, calendar, parity=parity))
            report["markdown"] = (
                Path(paths["markdown"]).name if paths else f"{config.symbol}_{config.timeframe}.md"
            )
            batch_reports.setdefault(str(config.strategy), []).append(report)
            print(
                f"{config.strategy} {config.symbol} {config.timeframe} "
                f"net_profit={result.metrics['net_profit']}"
            )
        except DataUnavailable as run_error:
            errors.append(f"{config.strategy}/{config.symbol}/{config.timeframe}: {run_error}")
    if not args.no_write:
        for strategy, reports in batch_reports.items():
            root = Path(args.output or "strategies") / strategy / "backtests" / run_id
            write_summary(
                root,
                strategy,
                reports,
                {
                    "schema_version": 1,
                    "strategy": strategy,
                    "run_id": run_id,
                    "reports": [
                        {
                            "symbol": row["symbol"],
                            "timeframe": row["timeframe"],
                            "parity": row["parity"],
                        }
                        for row in reports
                    ],
                },
            )
    return errors
