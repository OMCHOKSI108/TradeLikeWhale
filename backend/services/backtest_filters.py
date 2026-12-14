"""Shared predicates for stored backtest list filters."""

from __future__ import annotations

from typing import Any


def matches_run(
    run: dict[str, Any],
    *,
    strategy: str | None,
    symbol: str | None,
    timeframe: str | None,
    engine: str | None,
    start: str | None,
    end: str | None,
) -> bool:
    if strategy and run.get("strategy") != strategy:
        return False
    if symbol and str(run.get("symbol", "")).upper() != symbol.upper():
        return False
    if timeframe and run.get("timeframe") != timeframe:
        return False
    profile = (run.get("fee_regime") or {}).get("profile")
    if engine and profile != engine.lower() and run.get("engine") != engine:
        return False
    window = run.get("window") or {}
    run_start = str(run.get("start") or window.get("start") or "")
    run_end = str(run.get("end") or window.get("end") or "")
    if start and run_end and run_end < start:
        return False
    if end and run_start and run_start > end:
        return False
    return True


__all__ = ["matches_run"]
