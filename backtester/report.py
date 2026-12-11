"""Deterministic JSON/CSV report writer for simulated results."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from backtester.artifacts import strategy_source_path
from backtester.assumptions import build as build_assumptions
from backtester.engine import BacktestResult
from backtester.report_sections import render_trade_sections


def normalize(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        try:
            return normalize(value.to_dict(orient="records"))
        except TypeError:
            return normalize(value.to_dict())
    if hasattr(value, "item"):
        return normalize(value.item())
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if is_dataclass(value) and not isinstance(value, type):
        return normalize(asdict(value))
    if isinstance(value, dict):
        return {str(key): normalize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalize(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def build_report(
    result: BacktestResult,
    calendar: str,
    parity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config = result.config
    strategy_version = None
    if config.strategy:
        try:
            from strategies.registry import spec

            strategy_version = spec(config.strategy).get("version")
        except (ImportError, ValueError):
            strategy_version = None
    report = {
        "schema_version": 1,
        "engine": "research.backtesting.workflow",
        "simulation_only": True,
        "live_trading": False,
        "strategy": config.strategy or "custom",
        "strategy_version": strategy_version,
        "symbol": config.symbol,
        "timeframe": config.timeframe,
        "cost_profile": config.cost_profile,
        "config": config.to_dict(),
        "data": result.history.meta(),
        "parameters": result.parameters,
        "signal_counts": result.signals,
        "assumptions": build_assumptions(config, calendar),
        "metrics": result.metrics,
        "daily_returns": result.daily_returns,
        "monthly_returns": result.monthly_returns,
        "equity_curve": result.snapshots,
        "drawdown_curve": result.drawdown,
        "trades": result.trades,
        "rejections": result.rejections,
    }
    if parity is not None:
        report["parity"] = parity
    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Render the reproducible report summary without embedding trade data."""
    lines = [
        f"# Backtest: {report.get('strategy', 'custom')}",
        "",
        f"- Symbol: {report.get('symbol', '')}",
        f"- Timeframe: {report.get('timeframe', '')}",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    if report.get("strategy_version") is not None:
        lines[4:4] = [f"- Strategy version: {report['strategy_version']}"]
    data = report.get("data", {})
    if data.get("start") is not None and data.get("end") is not None:
        lines[5:5] = [
            f"- Data: {data['start']} -> {data['end']} ({data.get('rows', '?')} bars)",
            f"- Cost profile: {report.get('cost_profile') or 'default'}",
            f"- Parameters: {json.dumps(report.get('parameters', {}), sort_keys=True)}",
            "",
        ]
    metrics = report.get("metrics", {})
    for key in sorted(metrics):
        lines.append(f"| {key} | {metrics[key]} |")
    trades = report.get("trades", [])
    if trades:
        lines.extend(["", *render_trade_sections(trades)])
    parity = report.get("parity")
    if parity is not None:
        lines.extend(
            [
                "",
                "## Parity",
                "",
                "| Metric | Value |",
                "| --- | ---: |",
            ]
        )
        for key in sorted(parity):
            if key == "matched":
                continue
            lines.append(f"| {key} | {parity[key]} |")
    return "\n".join(lines) + "\n"


def _digest(value: Any) -> str:
    encoded = json.dumps(normalize(value), sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _file_digest(path: str) -> str | None:
    source = Path(path)
    if not source.is_file():
        return None
    return "sha256:" + hashlib.sha256(source.read_bytes()).hexdigest()


def build_manifest(report: dict[str, Any]) -> dict[str, Any]:
    """Build stable inputs metadata for exact run reproduction."""
    strategy = str(report.get("strategy", "custom"))
    strategy_source = strategy_source_path(strategy)
    strategy_path = Path(strategy_source) if strategy_source else Path()
    data = dict(report.get("data", {}))
    data["sha256"] = _file_digest(str(data.get("path", "")))
    return {
        "schema_version": 1,
        "engine": "backtester",
        "strategy": strategy,
        "strategy_source": strategy_source,
        "strategy_source_hash": _file_digest(str(strategy_path)) if strategy_source else None,
        "config_hash": _digest(report.get("config", {})),
        "dataset": data,
        "parameters": report.get("parameters", {}),
        "assumptions": report.get("assumptions", {}),
    }


def _csv(frame: pd.DataFrame, path: Path) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False)
    temporary.replace(path)


def write_reports(
    result: BacktestResult,
    calendar: str,
    *,
    name: str | None = None,
    output_dir: str | Path | None = None,
    parity: dict[str, Any] | None = None,
) -> dict[str, str]:
    root = Path(output_dir or result.config.output_dir)
    root.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", name or result.config.run_name)
    json_path = root / f"{stem}.json"
    equity_path = root / f"{stem}_equity.csv"
    drawdown_path = root / f"{stem}_drawdown.csv"
    trades_path = root / f"{stem}_trades.csv"
    markdown_path = root / f"{stem}.md"
    manifest_path = root / f"{stem}.run.json"
    report = normalize(build_report(result, calendar, parity=parity))
    temporary = json_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, allow_nan=False, indent=2, sort_keys=True) + "\n")
    temporary.replace(json_path)
    markdown_path.write_text(render_markdown(report))
    manifest_path.write_text(
        json.dumps(build_manifest(report), allow_nan=False, indent=2, sort_keys=True) + "\n"
    )
    _csv(pd.DataFrame(result.snapshots), equity_path)
    _csv(pd.DataFrame(result.drawdown), drawdown_path)
    _csv(pd.DataFrame([asdict(trade) for trade in result.trades]), trades_path)
    return {
        "report": str(json_path),
        "equity": str(equity_path),
        "drawdown": str(drawdown_path),
        "trades": str(trades_path),
        "markdown": str(markdown_path),
        "manifest": str(manifest_path),
    }
