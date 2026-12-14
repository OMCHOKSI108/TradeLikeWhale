"""Adapt a queued research command to the backtest workflow."""

import os
from pathlib import Path

from backtester.config import config_from_mapping
from backtester.engine import run
from backtester.report import write_reports


def _mapping(payload: dict) -> dict:
    costs = {
        "spread": payload.get("spread"),
        "spread_bps": payload.get("spread_bps"),
        "slippage_bps": payload.get("slippage_bps", 1.0),
        "commission_per_lot": payload.get("commission_per_lot"),
        "delay_bars": payload.get("delay_bars", 1),
    }
    risk = {
        "sl_atr": payload.get("sl_atr", 1.5),
        "tp_atr": payload.get("tp_atr", 2.0),
    }
    parameters = dict(payload.get("parameters") or {})
    initial_balance = payload.get("initial_balance")
    if initial_balance is None and parameters.get("initial_balance") is not None:
        initial_balance = float(parameters["initial_balance"])
    return {
        "symbol": payload["symbol"],
        "timeframe": payload["timeframe"],
        "start": payload.get("start"),
        "end": payload.get("end"),
        "initial_balance": float(initial_balance if initial_balance is not None else 10000.0),
        "leverage": payload.get("leverage"),
        "strategy": payload.get("strategy", "EnsembleBestStrategy"),
        "parameters": parameters,
        "sizing": {
            "mode": payload.get("sizing_mode", "fixed"),
            "lot": payload.get("lot", 0.01),
            "risk_percent": payload.get("risk_percent", 1.0),
        },
        "costs": costs,
        "risk": risk,
        "max_positions": payload.get("max_positions", 5),
        "seed": payload.get("seed", 42),
        "output_dir": os.getenv("REPORTS_DIR", "reports"),
    }


def run_job(job: dict) -> dict:
    config = config_from_mapping(_mapping(job["payload"]))
    result = run(config)
    calendar = "crypto" if config.symbol.startswith(("BTC", "ETH")) else "fx"
    paths = write_reports(result, calendar, name=job["id"], fee_regimes=True)
    return {
        "report": Path(paths["report"]).name,
        "equity": Path(paths["equity"]).name,
        "drawdown": Path(paths["drawdown"]).name,
        "trades": Path(paths["trades"]).name,
        "seed": job["payload"].get("seed", 42),
        "kind": "strategy_backtest",
        "metrics": result.metrics,
    }
