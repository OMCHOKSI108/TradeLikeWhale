"""Deterministic JSON/CSV report writer for simulated results."""

import json
import math
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from research.backtesting.workflow.engine import BacktestResult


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


def build_report(result: BacktestResult, calendar: str) -> dict[str, Any]:
    config = result.config
    costs = config.costs
    return {
        "schema_version": 1,
        "engine": "research.backtesting.workflow",
        "simulation_only": True,
        "live_trading": False,
        "strategy": config.strategy or "custom",
        "symbol": config.symbol,
        "timeframe": config.timeframe,
        "config": config.to_dict(),
        "data": result.history.meta(),
        "parameters": result.parameters,
        "signal_counts": result.signals,
        "assumptions": {
            "signal_timing": "indicators and signal use the closed bar only",
            "fill_model": f"market fill at next bar open after {costs.delay_bars} bar delay",
            "spread": (
                f"{costs.spread} absolute"
                if costs.spread is not None
                else f"{costs.spread_bps if costs.spread_bps is not None else 'symbol default'} bps"
            ),
            "slippage_bps": costs.slippage_bps,
            "commission_per_lot": (
                costs.commission_per_lot
                if costs.commission_per_lot is not None
                else "symbol default"
            ),
            "stop_rule": "if stop and target are both touched in one bar, stop is assumed first",
            "gaps": "gapped stops fill at the bar open, never at a better price",
            "sizing": config.sizing.mode,
            "risk_percent_of_balance": config.sizing.risk_percent,
            "fixed_lot": config.sizing.lot,
            "max_positions": config.max_positions,
            "max_positions_per_symbol": config.max_positions_per_symbol,
            "annualization_calendar": calendar,
            "sharpe_window": "all simulated bar returns, including the indicator warmup",
            "data_source": "local historical CSV; sorted, deduplicated, UTC",
            "safety": "no broker connection, no live orders, ALLOW_LIVE_TRADING untouched",
        },
        "metrics": result.metrics,
        "daily_returns": result.daily_returns,
        "monthly_returns": result.monthly_returns,
        "equity_curve": result.snapshots,
        "drawdown_curve": result.drawdown,
        "trades": result.trades,
        "rejections": result.rejections,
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
) -> dict[str, str]:
    root = Path(output_dir or result.config.output_dir)
    root.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", name or result.config.run_name)
    json_path = root / f"{stem}.json"
    equity_path = root / f"{stem}_equity.csv"
    drawdown_path = root / f"{stem}_drawdown.csv"
    trades_path = root / f"{stem}_trades.csv"
    report = normalize(build_report(result, calendar))
    temporary = json_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, allow_nan=False, indent=2, sort_keys=True) + "\n")
    temporary.replace(json_path)
    _csv(pd.DataFrame(result.snapshots), equity_path)
    _csv(pd.DataFrame(result.drawdown), drawdown_path)
    _csv(pd.DataFrame([asdict(trade) for trade in result.trades]), trades_path)
    return {
        "report": str(json_path),
        "equity": str(equity_path),
        "drawdown": str(drawdown_path),
        "trades": str(trades_path),
    }
