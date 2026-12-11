"""Shared writer for stored backtest runs.

Every strategy engine writes the same seven files, so the dashboard can open any
run the same way:

    manifest.json    identity, window, costs, headline metrics
    summary.json     full statistics table, monthly rows, streaks
    detail.json      summary + sampled equity + year/day buckets + extremes + trades
    trades.csv       every trade
    equity.csv       per-bar balance/equity
    job.json         the submitted payload and every resolved parameter
    reproduce.sh     the exact CLI command that regenerates the run

Nothing in here computes a number: it only formats values a completed simulation
already produced. If a value is missing it is written as null rather than being
filled in with a guess.
"""

from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from backtester import artifacts as _artifact_values
from backtester.artifacts import (
    bucket,
    equity_series,
    extremes,
    metrics,
    write_json,
)

plain = _artifact_values.plain
safe_run_id = _artifact_values.safe_run_id

FILES = {
    "manifest": "manifest.json",
    "summary": "summary.json",
    "detail": "detail.json",
    "trades": "trades.csv",
    "equity": "equity.csv",
    "config": "job.json",
    "reproduce": "reproduce.sh",
}


def _costs(params, spread_note: str) -> dict:
    return {
        "slippage_points": params.slippage_points,
        "commission_per_lot": params.commission_per_lot,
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
    params,
    summary: dict,
    result,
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
        "yearly": bucket(trades, lambda t: t.exit_time[:4]),
        "daily": bucket(trades, lambda t: t.exit_time[:10]),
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
