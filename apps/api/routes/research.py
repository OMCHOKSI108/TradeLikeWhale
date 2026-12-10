import json
import os
import re
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from apps.api.auth import verify_token
from apps.api.routes.control import command
from core.strategies.parameters import validate_parameters
from research.backtesting.contract_specs import SYMBOL_SPECS
from shared.persistence.state import read_state

router = APIRouter()

# Files a stored run is allowed to serve. Anything else in the folder (or any
# path traversal attempt) is rejected.
RUN_FILES = {
    "manifest.json",
    "summary.json",
    "detail.json",
    "trades.csv",
    "equity.csv",
    "job.json",
    "reproduce.sh",
}
RUN_ID = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$"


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


# --------------------------------------------------------------------------- #
# Stored backtests. Every field below is read from artefacts an actual
# simulation pass wrote; nothing here invents numbers.
# --------------------------------------------------------------------------- #


# Every engine writes its own folder under reports/; a stored run id is unique
# across engines, so lookups just search each root in turn.
ENGINE_ROOTS = (("trendline", "BACKTEST_DIR"), ("pdhl", "PDHL_BACKTEST_DIR"))


def _runs_roots() -> list[Path]:
    reports = Path(os.getenv("REPORTS_DIR", "reports"))
    roots = []
    for folder, variable in ENGINE_ROOTS:
        configured = os.getenv(variable)
        roots.append(Path(configured) if configured else reports / folder)
    return roots


def _read_json(path: Path) -> dict:
    with path.open() as handle:
        return json.load(handle)


def _run_directory(run_id: str) -> Path:
    if not re.fullmatch(RUN_ID, run_id):
        raise HTTPException(404, "Run not found")
    for candidate in _runs_roots():
        root = candidate.resolve()
        directory = (root / run_id).resolve()
        if directory.parent == root and directory.is_dir():
            return directory
    raise HTTPException(404, "Run not found")


@router.get("/research/backtests/datasets")
def backtest_datasets(email=Depends(verify_token)):
    """Symbols/timeframes that actually have a CSV on disk."""
    root = Path(os.getenv("DATA_DIR", "data"))
    found: dict[tuple[str, str], dict] = {}
    for folder in sorted(root.glob("*_time")):
        timeframe = folder.name[: -len("_time")]
        suffix = f"_{timeframe}"
        for path in sorted(folder.glob("*.csv")):
            on_disk = path.stem
            if on_disk.endswith(suffix):
                on_disk = on_disk[: -len(suffix)]
            if on_disk not in SYMBOL_SPECS and f"{on_disk}#" in SYMBOL_SPECS:
                on_disk = f"{on_disk}#"
            key = (on_disk.rstrip("#"), timeframe)
            spec = SYMBOL_SPECS.get(on_disk.rstrip("#"))
            # Prefer the plain symbol file (XAUUSD over XAUUSD#); both resolve
            # to the same contract spec, the plain one carries real asks.
            if key in found and on_disk.endswith("#"):
                continue
            found[key] = {
                "symbol": on_disk,
                "timeframe": timeframe,
                "bytes": path.stat().st_size,
                "supported": spec is not None,
                "ask_source": spec["ask_source"] if spec else None,
            }
    datasets = [found[key] for key in sorted(found)]
    # Higher traded timeframes are built on demand from the M15 feed (see
    # research/backtesting/feed.py), so advertise them wherever a supported M15
    # file exists and no native file shadows it.
    present = {(row["symbol"].rstrip("#"), row["timeframe"]) for row in datasets}
    derived = []
    for row in datasets:
        base = row["symbol"].rstrip("#")
        if row["timeframe"] != "15min" or not row["supported"]:
            continue
        for timeframe in ("30min", "1hr", "4hr"):
            if (base, timeframe) in present:
                continue
            derived.append({**row, "timeframe": timeframe, "derived_from": "15min"})
            present.add((base, timeframe))
    datasets = sorted(datasets + derived, key=lambda row: (row["symbol"], row["timeframe"]))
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
    runs = []
    for root in _runs_roots():
        for manifest in sorted(root.glob("*/manifest.json")):
            try:
                runs.append(_read_json(manifest))
            except (OSError, ValueError):
                continue
    runs.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return {"runs": runs}


@router.get("/research/backtests/{run_id}")
def backtest_detail(run_id: str, email=Depends(verify_token)):
    directory = _run_directory(run_id)
    detail = directory / "detail.json"
    if detail.is_file():
        return _read_json(detail)
    manifest = directory / "manifest.json"
    if not manifest.is_file():
        raise HTTPException(404, "Run not found")
    return {"manifest": _read_json(manifest)}


@router.get("/research/backtests/{run_id}/files/{name}")
def backtest_file(run_id: str, name: str, email=Depends(verify_token)):
    if name not in RUN_FILES:
        raise HTTPException(404, "File not found")
    directory = _run_directory(run_id)
    path = directory / name
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, filename=name)
