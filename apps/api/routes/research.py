from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from apps.api.auth import verify_token
from apps.api.routes.control import command
from backend.core.strategies.parameters import validate_parameters
from backend.services.backtest_service import (
    RUN_FILES,
    ReportNotFound,
    RunNotFound,
    list_datasets,
    list_reports,
    list_runs,
    read_json,
    report_file,
    run_directory,
)
from research.backtesting.contract_specs import SYMBOL_SPECS
from shared.persistence.state import read_state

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
            "report meaningless PnL. Add it to research/backtesting/contract_specs.py first.",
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
def backtest_runs(email=Depends(verify_token)):
    return {"runs": list_runs()}


@router.get("/research/backtests/{run_id}")
def backtest_detail(run_id: str, email=Depends(verify_token)):
    try:
        directory = run_directory(run_id)
    except RunNotFound as error:
        raise HTTPException(404, str(error)) from error
    detail = directory / "detail.json"
    if detail.is_file():
        return read_json(detail)
    manifest = directory / "manifest.json"
    if not manifest.is_file():
        raise HTTPException(404, "Run not found")
    return {"manifest": read_json(manifest)}


@router.get("/research/backtests/{run_id}/files/{name}")
def backtest_file(run_id: str, name: str, email=Depends(verify_token)):
    if name not in RUN_FILES:
        raise HTTPException(404, "File not found")
    try:
        directory = run_directory(run_id)
    except RunNotFound as error:
        raise HTTPException(404, str(error)) from error
    path = directory / name
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, filename=name)
