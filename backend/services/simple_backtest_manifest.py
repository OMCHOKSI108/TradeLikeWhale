"""Shape one simple-backtester run as the manifests the backtest API serves.

The runner writes a per-run ``metrics.json`` with both fee regimes.  Each regime
becomes its own list entry so the dashboard can compare MT5 and Delta costs
side by side without a custom payload.
"""

from __future__ import annotations

from typing import Any

from backend.services.simple_backtest_artifacts import (
    PROFILES,
    load,
    logical_id,
    run_directories,
    trades_name,
)


def metric_block(metrics: dict[str, Any]) -> dict[str, Any]:
    """Expose the calculator's names plus the aliases the dashboard reads."""

    return {
        **metrics,
        "return_pct": metrics.get("total_return_pct"),
        "win_rate": metrics.get("win_rate_pct"),
        "max_drawdown_pct": metrics.get("max_drawdown_pct"),
    }


def manifest_for(loaded: dict[str, Any], profile: str) -> dict[str, Any] | None:
    record = loaded["record"]
    block = loaded["metrics"].get("regimes", {}).get(profile)
    if not isinstance(block, dict) or not isinstance(block.get("metrics"), dict):
        return None
    metrics = block["metrics"]
    data = record.get("data", {}) if isinstance(record.get("data"), dict) else {}
    run_id = str(record.get("run_id") or loaded["directory"].name.rsplit("_", 1)[-1])
    symbol = str(record.get("symbol") or "")
    timeframe = str(record.get("timeframe") or "")
    return {
        "id": logical_id(run_id, profile),
        "engine": "simple",
        "strategy": record.get("strategy"),
        "preset": "simple",
        "symbol": symbol,
        "timeframe": timeframe,
        "start": data.get("start"),
        "end": data.get("end"),
        "created_at": data.get("end") or "",
        "window": {
            "start": data.get("start"),
            "end": data.get("end"),
            "rows": record.get("rows_used"),
        },
        "metrics": metric_block(metrics),
        "costs": block.get("costs", {}),
        "contract": record.get("contract") or {},
        "files": {
            "manifest": "manifest.json",
            "metrics": "metrics.json",
            "trades": trades_name(symbol, timeframe, profile),
            "equity": f"equity_curve_{profile}.csv",
            "report": "report.md",
        },
        "fee_regime": {
            "profile": profile,
            "key": block.get("key"),
            "label": block.get("label"),
        },
        "split": block.get("split"),
    }


def list_simple_runs(strategy: str | None = None) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for directory in run_directories():
        loaded = load(directory)
        if loaded is None:
            continue
        if strategy is not None and loaded["record"].get("strategy") != strategy:
            continue
        for profile in PROFILES:
            manifest = manifest_for(loaded, profile)
            if manifest is not None and manifest["id"] not in seen:
                seen.add(manifest["id"])
                runs.append(manifest)
    return runs


__all__ = ["list_simple_runs", "manifest_for", "metric_block"]
