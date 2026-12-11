"""Run a BoomingBulls PDHL backtest from a queued research command.

Simulation only: reads the local bid/ask CSV and writes artefacts under
``reports/pdhl/<run_id>/``. No broker, no MT5 gateway, no live-trading flag.
"""

import os
from pathlib import Path

from backtester.artifacts import safe_run_id
from backtester.run_artifacts import store_run
from research.archive.pdhl.params import OVERRIDES, build, with_contract
from research.archive.pdhl.simulate import run
from research.backtesting.contract_specs import spec_for
from research.backtesting.feed import load_bid_ask
from strategies.TrendlineBreakTrendVol.python.stats import summarize

STRATEGY = "BoomingBulls PDHL"
ENGINE = "pdhl"
PRESET = "pdhl"


def run_root() -> Path:
    """Directory that holds one sub-folder per stored run."""
    configured = os.getenv("PDHL_BACKTEST_DIR")
    if configured:
        return Path(configured)
    return Path(os.getenv("REPORTS_DIR", "reports")) / "pdhl"


def _params(payload: dict):
    overrides = {key: payload[key] for key in OVERRIDES if payload.get(key) is not None}
    params = build(**overrides)
    spec = spec_for(payload["symbol"])
    return with_contract(params, payload["symbol"], spec)


def _reproduce(payload: dict, run_id: str) -> str:
    lines = [
        "#!/usr/bin/env bash",
        "set -euo pipefail",
        "# Exact reproduction of a stored BoomingBulls PDHL run (simulation only).",
        "python -m research.archive.pdhl.cli \\",
        f"  --symbol '{payload['symbol']}' \\",
        f"  --timeframe {payload.get('timeframe', '15min')} \\",
    ]
    if payload.get("start"):
        lines.append(f"  --start {payload['start']} \\")
    if payload.get("end"):
        lines.append(f"  --end {payload['end']} \\")
    lines.extend(
        [
            f"  --initial-balance {payload.get('initial_balance', 10_000.0)} \\",
            f"  --out reports/pdhl/{run_id}",
            "",
        ]
    )
    return "\n".join(lines)


def run_job(job: dict, output_dir: str | Path | None = None) -> dict:
    """Execute one stored PDHL backtest and return the worker result payload."""
    payload = job["payload"]
    run_id = safe_run_id(job["id"])
    # Validate parameters and the contract spec before creating the folder, so
    # a rejected request cannot leave an empty run behind.
    params = _params(payload)
    directory = (Path(output_dir) if output_dir else run_root()) / run_id
    directory.mkdir(parents=True, exist_ok=True)

    timeframe = payload.get("timeframe", "15min")
    frame, data_path = load_bid_ask(
        payload["symbol"],
        timeframe,
        start=payload.get("start"),
        end=payload.get("end"),
    )
    result = run(frame, params)
    summary = summarize(result)
    summary["timeframe"] = timeframe
    summary["strategy"] = STRATEGY
    summary["rules"] = {
        "setup": "sweep of the previous session high/low, close back inside",
        "confirmation": (
            f"close beyond the sweep bar + EMA({params.ema_period}) turning, "
            f"within {params.confirm_bars} bars"
        ),
        "entry": "next bar open",
        "stop": "sweep extreme + sweep_buffer_atr x ATR",
        "target": f"{params.rr:g}R",
        "trail": (
            f"from {params.trail_trigger_r:g}R in profit, stop = "
            f"{params.trail_lock:.0%} of the best profit (bar close)"
        ),
        "session_clock": "broker server day = UTC+2",
    }

    spec = spec_for(payload["symbol"])
    spread_note = (
        "real ask columns from the source CSV"
        if spec["ask_source"] == "feed"
        else f"synthetic ask = bid + {spec['synthetic_spread_pct']}% of close"
    )
    return store_run(
        directory=directory,
        run_id=run_id,
        engine=ENGINE,
        strategy=STRATEGY,
        preset=PRESET,
        payload=payload,
        params=params,
        summary=summary,
        result=result,
        data_path=data_path,
        reproduce=_reproduce(payload, run_id),
        spread_note=spread_note,
    )
