from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from backend.api.auth import verify_token
from backend.services.readiness_service import ReadinessService
from backend.services.status_service import StatusService
from backend.shared.persistence.health import check_database
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.recent import get_recent_trades_db
from backend.shared.persistence.state import read_state

router = APIRouter()
status_service = StatusService(
    read_state=read_state,
    recent_trades=get_recent_trades_db,
    load_config=load_config,
)
readiness_service = ReadinessService(check_database=check_database)


@router.get("/health")
@router.get("/api/health")
def health():
    return {"status": "ok", "service": "api", "trading_owner": "worker"}


@router.get("/ready")
@router.get("/api/ready")
def ready():
    return readiness_service.check()


@router.get("/stats")
@router.get("/api/stats")
def stats(email=Depends(verify_token)):
    return status_service.stats()


@router.get("/risk/status")
@router.get("/api/risk-status")
@router.get("/api/risk/status", operation_id="risk_api_risk_status_canonical_get")
def risk(response: Response, email=Depends(verify_token)):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return status_service.risk()


@router.get("/api/connection")
def connection(
    source: Literal["mt5", "delta"] = Query("mt5"),
    email=Depends(verify_token),
):
    configured = load_config().trading_provider
    if source != configured:
        return {
            "source": source,
            "status": "disconnected",
            "error": "Broker is not the selected trading provider",
            "updated_at": None,
        }
    return status_service.connection(source)


class SizeRequest(BaseModel):
    symbol: str
    risk_percent: float = Field(gt=0, le=100)
    sl_distance: float = Field(gt=0, allow_inf_nan=False)


@router.post("/api/risk/position-size")
def position_size(body: SizeRequest, email=Depends(verify_token)):
    try:
        return status_service.position_size(body.symbol, body.risk_percent, body.sl_distance)
    except ValueError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/api/strategy/active")
def active_strategy(email=Depends(verify_token)):
    config = load_config()
    return {
        "active_strategy_name": config.active_strategy_name,
        "symbols": config.symbols_enabled,
        "parameters": config.strategy_params,
    }
