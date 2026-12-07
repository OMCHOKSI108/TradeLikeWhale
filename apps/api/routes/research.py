import os
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from apps.api.auth import verify_token
from apps.api.routes.control import command
from core.strategies.parameters import validate_parameters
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
        "train_lstm",
        "train_rl",
    ]
    symbol: str = Field("EURUSD", pattern=r"^[A-Za-z0-9#._+-]{1,40}$")
    timeframe: Literal["1min", "5min", "15min", "30min", "1hr", "4hr", "1day"] = "15min"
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
    return command(f"research:{body.kind}", body.model_dump(), email)


@router.get("/research/status")
def status(email=Depends(verify_token)):
    return read_state("research", {"status": "waiting"})


@router.get("/reports")
def reports(email=Depends(verify_token)):
    root = Path(os.getenv("REPORTS_DIR", "reports"))
    return {
        "reports": [
            {"name": p.name, "bytes": p.stat().st_size}
            for p in sorted(root.glob("*"))
            if p.is_file() and p.suffix in {".json", ".csv"}
        ]
    }


@router.get("/reports/{name}")
def report(name: str, email=Depends(verify_token)):
    root = Path(os.getenv("REPORTS_DIR", "reports")).resolve()
    path = (root / name).resolve()
    if path.parent != root or path.suffix not in {".json", ".csv"} or not path.is_file():
        raise HTTPException(404, "Report not found")
    return FileResponse(path, filename=path.name)
