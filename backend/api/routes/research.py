from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from backend.api.auth import verify_token
from backend.api.routes.control import command
from backend.core.strategies.parameters import validate_parameters
from backend.services.backtest_datasets import list_datasets
from backend.services.backtest_service import (
    ReportNotFound,
    RunNotFound,
    filtered_trade_csv,
    list_reports,
    list_runs,
    report_file,
    run_detail,
    run_file,
)
from backend.shared.persistence.state import read_state
from backtester.contract_specs import SYMBOL_SPECS

router = APIRouter()


class ResearchJob(BaseModel):
    kind: Literal[
        "backtest",
        "optimize",
        "master",
        "portfolio",
        "ma_atr",
        "strategy_backtest",
        "trendline",
        "pdhl",
        "train_lstm",
        "train_rl",
    ]
    symbol: str = Field("EURUSD", pattern=r"^[A-Za-z0-9#._+-]{1,40}$")
    timeframe: Literal["1min", "5min", "15min", "30min", "1hr", "4hr", "1day"] = "15min"
    preset: Literal[
        "ea_default",
        "trend_vol",
        "trend_vol_balanced",
        "raw_pine",
        "swing",
        "pdhl",
    ] = "trend_vol"
    parameters: dict = Field(default_factory=dict)
    candles: int = Field(1000, ge=320, le=10000)
    trials: int = Field(20, ge=1, le=200)
    monte_carlo_runs: int = Field(100, ge=10, le=1000)
    seed: int = Field(42, ge=0, le=2147483647)
    strategy: str = Field("EnsembleBestStrategy", pattern=r"^[A-Za-z0-9_-]{1,60}$")
    start: str | None = Field(None, max_length=40)
    end: str | None = Field(None, max_length=40)
    initial_balance: float = Field(10000.0, gt=0, le=1_000_000_000)
    leverage: float | None = Field(None, gt=0, le=1000)
    sizing_mode: Literal["fixed", "risk_percent"] = "fixed"
    lot: float = Field(0.01, gt=0, le=100)
    risk_percent: float = Field(1.0, gt=0, le=100)
    spread: float | None = Field(None, ge=0)
    spread_bps: float | None = Field(None, ge=0)
    slippage_bps: float = Field(1.0, ge=0)
    commission_per_lot: float | None = Field(None, ge=0)
    delay_bars: int = Field(1, ge=1, le=10)
    sl_atr: float = Field(1.5, gt=0)
    tp_atr: float = Field(2.0, gt=0)
    max_positions: int = Field(5, ge=1, le=100)


@router.post("/research/jobs", status_code=202)
def submit_job(body: ResearchJob, email=Depends(verify_token)):
    try:
        validate_parameters(body.parameters)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if body.kind in {"trendline", "pdhl"} and body.symbol.rstrip("#") not in SYMBOL_SPECS:
        raise HTTPException(
            422,
            f"{body.symbol} has no verified contract spec, so a backtest would "
            "report meaningless PnL. Add it to backtester/contract_specs.py first.",
        )
    return command(f"research:{body.kind}", body.model_dump(), email)


@router.get("/research/status")
def status(email=Depends(verify_token)):
    return read_state("research", {"status": "waiting"})


@router.get("/reports")
def reports(email=Depends(verify_token)):
    return {"reports": list_reports()}


@router.get("/reports/{name}")
def report(name: str, email=Depends(verify_token)):
    try:
        path = report_file(name)
    except ReportNotFound as error:
        raise HTTPException(404, str(error)) from error
    return FileResponse(path, filename=path.name)


# --------------------------------------------------------------------------- #
# Stored backtests. Every field below is read from artefacts an actual
# simulation pass wrote; nothing here invents numbers.
# --------------------------------------------------------------------------- #


@router.get("/research/backtests/datasets")
def backtest_datasets(email=Depends(verify_token)):
    datasets = list_datasets()
    return {
        "datasets": datasets,
        "presets": [
            "pdhl",
            "trend_vol",
            "trend_vol_balanced",
            "raw_pine",
            "ea_default",
            "swing",
        ],
    }


@router.get("/research/backtests")
def backtest_runs(
    strategy: str | None = None,
    symbol: str | None = None,
    timeframe: str | None = None,
    engine: str | None = None,
    start: str | None = None,
    end: str | None = None,
    email=Depends(verify_token),
):
    return {
        "runs": list_runs(
            strategy,
            symbol=symbol,
            timeframe=timeframe,
            engine=engine,
            start=start,
            end=end,
        )
    }


@router.get("/research/backtests/{run_id}")
def backtest_detail(
    run_id: str,
    start: str | None = None,
    end: str | None = None,
    email=Depends(verify_token),
):
    try:
        return run_detail(run_id, start=start, end=end)
    except RunNotFound as error:
        raise HTTPException(404, str(error)) from error


@router.get("/research/backtests/{run_id}/files/{name}")
def backtest_file(
    run_id: str,
    name: str,
    start: str | None = None,
    end: str | None = None,
    email=Depends(verify_token),
):
    if name == "trades.csv" and (start or end):
        try:
            content = filtered_trade_csv(run_id, start=start, end=end)
        except RunNotFound as error:
            raise HTTPException(404, str(error)) from error
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{run_id}-trades.csv"'},
        )
    try:
        path = run_file(run_id, name)
    except RunNotFound as error:
        raise HTTPException(404, str(error)) from error
    return FileResponse(path, filename=path.name)
