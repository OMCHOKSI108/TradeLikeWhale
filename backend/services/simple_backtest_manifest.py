"""Shape one simple-backtester run as the manifests the backtest API serves.

The runner writes a per-run ``metrics.json`` with both fee regimes.  Each regime
becomes its own list entry so the dashboard can compare MT5 and Delta costs
side by side without a custom payload.
"""

from __future__ import annotations

from typing import Any

from backend.services.advanced_backtest_adapter import (
    advanced_blocks,
    advanced_metrics_block,
    is_advanced_run,
)
from backend.services.simple_backtest_artifacts import (
    PROFILES,
    equity_name,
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
    advanced = is_advanced_run(loaded)
    if advanced:
        block = advanced_blocks(loaded).get(profile)
        if not isinstance(block, dict) or not isinstance(block.get("summary"), dict):
            return None
        metrics = advanced_metrics_block(block["summary"], block.get("months"))
        costs = (record.get("costs") or {}).get(profile, {})
        engine, preset, split = "advanced", "advanced", None
    else:
        block = loaded["metrics"].get("regimes", {}).get(profile)
        if not isinstance(block, dict) or not isinstance(block.get("metrics"), dict):
            return None
        metrics = block["metrics"]
        costs = block.get("costs", {})
        engine, preset, split = "simple", "simple", block.get("split")
    data_map = record.get("data_by_regime") if isinstance(record.get("data_by_regime"), dict) else {}
    data = data_map.get(profile) if isinstance(data_map.get(profile), dict) else record.get("data", {})
    data = data if isinstance(data, dict) else {}
    run_id = str(record.get("run_id") or loaded["directory"].name.rsplit("_", 1)[-1])
    symbol = str(record.get("symbol") or "")
    timeframe = str(record.get("timeframe") or "")
    contracts = record.get("contracts") if isinstance(record.get("contracts"), dict) else {}
    contract = contracts.get(profile) if isinstance(contracts.get(profile), dict) else record.get("contract")
    return {
        "id": logical_id(run_id, profile),
        "engine": engine,
        "strategy": record.get("strategy"),
        "preset": preset,
        "symbol": symbol,
        "timeframe": timeframe,
        "start": data.get("start"),
        "end": data.get("end"),
        "created_at": data.get("end") or "",
        "window": {
            "start": data.get("start"),
            "end": data.get("end"),
            "rows": data.get("rows") or record.get("rows_used"),
        },
        "metrics": metric_block(metrics),
        "costs": costs,
        "contract": contract or {},
        "files": {
            "manifest": "manifest.json",
            "metrics": "metrics.json",
            "trades": trades_name(symbol, timeframe, profile, advanced=advanced),
            "equity": equity_name(loaded, profile),
            "report": "report.md",
            **({} if advanced else {"pdf": "report.pdf"}),
        },
        "fee_regime": {
            "profile": profile,
            "key": block.get("key") or costs.get("key"),
            "label": block.get("label") or costs.get("label"),
        },
        "split": split,
    }


def _matches(
    manifest: dict[str, Any],
    *,
    symbol: str | None,
    timeframe: str | None,
    engine: str | None,
    start: str | None,
    end: str | None,
) -> bool:
    if symbol and str(manifest.get("symbol", "")).upper() != symbol.upper():
        return False
    if timeframe and manifest.get("timeframe") != timeframe:
        return False
    if engine:
        needle = engine.lower()
        if (
            manifest.get("fee_regime", {}).get("profile") != needle
            and str(manifest.get("engine") or "").lower() != needle
        ):
            return False
    run_start = str(manifest.get("start") or "")
    run_end = str(manifest.get("end") or "")
    if start and run_end and run_end < start:
        return False
    if end and run_start and run_start > end:
        return False
    return True


def list_simple_runs(
    strategy: str | None = None,
    *,
    symbol: str | None = None,
    timeframe: str | None = None,
    engine: str | None = None,
    start: str | None = None,
    end: str | None = None,
) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for directory in run_directories():
        loaded = load(directory)
        if loaded is None:
            continue
        if strategy is not None and loaded["record"].get("strategy") != strategy:
            continue
        profiles = list(advanced_blocks(loaded)) if is_advanced_run(loaded) else list(PROFILES)
        for profile in profiles:
            manifest = manifest_for(loaded, profile)
            if (
                manifest is not None
                and _matches(
                    manifest,
                    symbol=symbol,
                    timeframe=timeframe,
                    engine=engine,
                    start=start,
                    end=end,
                )
                and manifest["id"] not in seen
            ):
                seen.add(manifest["id"])
                runs.append(manifest)
    return runs


__all__ = ["list_simple_runs", "manifest_for", "metric_block"]
