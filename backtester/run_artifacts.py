"""Write the reproducible artifact set for a completed backtest."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from backtester.artifacts import bucket, equity_series, extremes, metrics, write_json

FILES = {
    "manifest": "manifest.json",
    "summary": "summary.json",
    "detail": "detail.json",
    "trades": "trades.csv",
    "equity": "equity.csv",
    "config": "job.json",
    "reproduce": "reproduce.sh",
}


def _costs(params: Any, spread_note: str) -> dict[str, Any]:
    return {
        "slippage_points": params.slippage_points,
        "commission_per_lot": params.commission_per_lot,
        "max_loss_per_trade": params.max_loss_per_trade,
        "spread": spread_note,
        "contract_size": params.contract_size,
        "point": params.point,
    }


def store_run(
    *,
    directory: Path,
    run_id: str,
    engine: str,
    strategy: str,
    preset: str,
    payload: dict,
    params: Any,
    summary: dict,
    result: Any,
    data_path: Path,
    reproduce: str,
    spread_note: str,
) -> dict:
    """Write the seven stored-run files and return the worker result payload."""
    trades = result.trades
    detail = {
        "manifest": {},
        "summary": summary,
        "equity": equity_series(result.equity_curve),
        "yearly": bucket(trades, lambda trade: trade.exit_time[:4]),
        "daily": bucket(trades, lambda trade: trade.exit_time[:10]),
        "extremes": extremes(trades),
        "trades": [asdict(trade) for trade in trades],
    }
    manifest = {
        "id": run_id,
        "engine": engine,
        "strategy": strategy,
        "preset": preset,
        "symbol": payload["symbol"],
        "timeframe": payload.get("timeframe", "15min"),
        "start": payload.get("start"),
        "end": payload.get("end"),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "window": {
            "start": summary["data_start"],
            "end": summary["data_end"],
            "rows": summary["rows"],
        },
        "metrics": metrics(summary),
        "costs": _costs(params, spread_note),
        "files": dict(FILES),
    }
    detail["manifest"] = manifest
    write_json(directory / "manifest.json", manifest)
    write_json(directory / "summary.json", summary)
    write_json(directory / "detail.json", detail)
    write_json(
        directory / "job.json",
        {"payload": payload, "params": asdict(params), "data_file": str(data_path)},
    )
    pd.DataFrame([asdict(trade) for trade in trades]).to_csv(directory / "trades.csv", index=False)
    pd.DataFrame(result.equity_curve).to_csv(directory / "equity.csv", index=False)
    script = directory / "reproduce.sh"
    script.write_text(reproduce)
    script.chmod(0o755)
    return {
        "kind": engine,
        "run_id": run_id,
        "report": f"{run_id}/manifest.json",
        "metrics": manifest["metrics"],
    }
