import json
import os
import random
from pathlib import Path

import numpy as np

from core.market_data.indicators import add_all_indicators
from core.market_data.replay import load_candles


def execute(job):
    body = job["payload"]
    if body["kind"] == "trendline":
        from strategies.TrendlineBreakTrendVol.python.job import run_job as run_trendline

        return run_trendline(job)
    if body["kind"] == "pdhl":
        from research.backtesting.pdhl.job import run_job as run_pdhl

        return run_pdhl(job)
    if body["kind"] == "strategy_backtest":
        from backtester.job import run_job as run_workflow

        return run_workflow(job)
    random.seed(body["seed"])
    np.random.seed(body["seed"])
    symbol, timeframe = body["symbol"], body["timeframe"]
    frame = load_candles(symbol, timeframe).tail(body["candles"]).reset_index(drop=True)
    frame = frame.rename(columns={"time": "ts"})
    frame = add_all_indicators(frame)
    parameters = {**body["parameters"], "symbol": symbol}
    kind = body["kind"]
    if kind == "backtest":
        from strategies.EnsembleBestStrategy.python.optimization import (
            prepare_backtest_df,
        )
        from strategies.EnsembleBestStrategy.python.optimization import (
            run_backtest as run_ensemble_backtest,
        )

        stats, equity, trades = run_ensemble_backtest(
            prepare_backtest_df(frame, parameters), parameters
        )
        result = {"stats": stats, "equity": equity, "trades": trades}
    elif kind == "optimize":
        from strategies.EnsembleBestStrategy.python.optimization import run_optimization

        best, trials, study = run_optimization(frame, n_trials=body["trials"])
        result = {"parameters": best, "best_value": study.best_value}
    elif kind == "ma_atr":
        from research.backtesting.ma_atr.config.seed_manager import seed_mgr

        seed_mgr.reset(body["seed"])
        from research.backtesting.ma_atr.backtester.engine import (
            run_backtest as run_ma_atr_backtest,
        )

        result = run_ma_atr_backtest(
            frame, parameters, seed=body["seed"], mc_n_sim=body.get("monte_carlo_runs", 100)
        )
    elif kind in {"train_lstm", "train_rl"}:
        if kind == "train_lstm":
            from research.optimization.jobs.train_model import train_predictor

            train_predictor(symbol, timeframe)
        else:
            from research.optimization.jobs.train_rl_agent import train_rl_agent

            train_rl_agent(symbol, timeframe)
        result = {"status": "trained", "symbol": symbol, "timeframe": timeframe}
    else:
        from strategies.EnsembleBestStrategy.python.optimization import (
            find_best_portfolio_combo,
            run_master_optimization,
        )

        result = run_master_optimization(
            lambda name: {timeframe: load_candles(name, timeframe).rename(columns={"time": "ts"})},
            add_all_indicators,
            [symbol],
            [timeframe],
            n_candles=body["candles"],
            n_trials=body["trials"],
        )
        if kind == "portfolio":
            result = find_best_portfolio_combo(result)
    root = Path(os.getenv("REPORTS_DIR", "reports"))
    root.mkdir(parents=True, exist_ok=True)
    destination = root / f"{job['id']}.json"
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(normalize(result), allow_nan=False))
    temporary.replace(destination)
    return {"report": destination.name, "seed": body["seed"], "kind": kind}


def normalize(value):
    import math

    if hasattr(value, "to_dict"):
        try:
            return normalize(value.to_dict(orient="records"))
        except TypeError:
            return normalize(value.to_dict())
    if hasattr(value, "tolist"):
        return normalize(value.tolist())
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): normalize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalize(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
