"""Run a trendline backtest from a queued research command and store the result.

Every artefact this module writes comes from an actual simulation pass. Nothing
here touches a broker, the MT5 gateway or ``ALLOW_LIVE_TRADING``; it only reads
the local bid/ask CSV and writes JSON/CSV under ``reports/trendline/<run_id>/``.
"""

import os
from dataclasses import asdict, replace
from pathlib import Path

from backtester.artifacts import safe_run_id
from backtester.bid_ask_feed import load_bid_ask
from backtester.contract_specs import spec_for
from backtester.run_artifacts import store_run
from strategies.TrendlineBreakTrendVol.python.presets import build, build_monthly
from strategies.TrendlineBreakTrendVol.python.simulate import run
from strategies.TrendlineBreakTrendVol.python.stats import summarize

STRATEGY = "Trendline Break (LuxAlgo port)"
ENGINE = "trendline"

# Only these payload keys are allowed to override the preset. Everything else
# (unknown kwargs, arbitrary params) is rejected by ``build``/``replace``.
PARAM_FIELDS = (
    "initial_balance",
    "risk_percent",
    "max_loss_per_trade",
    "use_risk",
    "fixed_lot",
    "commission_per_lot",
    "slippage_points",
)


def run_root() -> Path:
    """Directory that holds one sub-folder per stored run."""
    configured = os.getenv("BACKTEST_DIR")
    if configured:
        return Path(configured)
    return Path(os.getenv("REPORTS_DIR", "reports")) / "trendline"


def _params(payload: dict):
    overrides = {key: payload[key] for key in PARAM_FIELDS if payload.get(key) is not None}
    preset = payload.get("preset", "ea_default")
    if preset == "trend_vol_monthly":
        # The live-account preset pins its own contract specs, 50x leverage and
        # per-symbol cost model; do not overwrite them with research specs.
        return build_monthly(payload["symbol"], **overrides)
    params = build(preset, **overrides)
    spec = spec_for(payload["symbol"])
    return replace(
        params,
        symbol=payload["symbol"].rstrip("#"),
        contract_size=spec["contract_size"],
        point=spec["point"],
        lot_min=spec["lot_min"],
        lot_step=spec["lot_step"],
        lot_max=spec["lot_max"],
        leverage=spec["leverage"],
    )


def _reproduce(payload: dict, run_id: str) -> str:
    start = payload.get("start") or ""
    end = payload.get("end") or ""
    balance = payload.get("initial_balance", 10_000.0)
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "# Exact reproduction of a stored run (simulation only).\n"
        "python -m strategies.TrendlineBreakTrendVol.python.cli \\\n"
        f"  --preset {payload.get('preset', 'ea_default')} \\\n"
        f"  --symbol '{payload['symbol']}' \\\n"
        f"  --timeframe {payload.get('timeframe', '15min')} \\\n"
        f"  --start {start} --end {end} \\\n"
        f"  --initial-balance {balance} \\\n"
        f"  --max-loss-per-trade {payload.get('max_loss_per_trade', 0.0)} \\\n"
        f"  --out reports/trendline/{run_id}\n"
    )


def run_job(job: dict, output_dir: str | Path | None = None) -> dict:
    """Execute one stored backtest and return the worker result payload."""
    payload = job["payload"]
    run_id = safe_run_id(job["id"])
    # Validate parameters and the symbol spec before touching the disk, so a
    # rejected request cannot leave an empty run folder behind.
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
    if params.no_trade_weekdays:
        summary["rules"] = {
            "no_trade_weekdays": list(params.no_trade_weekdays),
            "weekend_handling": ("no new entries Sat/Sun; open trades are held until SL/TP"),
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
        preset=payload.get("preset", "ea_default"),
        payload=payload,
        params=params,
        summary=summary,
        result=result,
        data_path=data_path,
        reproduce=_reproduce(payload, run_id),
        spread_note=spread_note,
    )


__all__ = ["run_job", "run_root", "safe_run_id", "asdict"]
