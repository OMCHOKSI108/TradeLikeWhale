from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.api.auth import verify_token
from backend.core.strategies.parameters import validate_parameters
from backend.services.command_status_service import CommandStatusService
from backend.services.configuration_service import ConfigurationService
from backend.shared.persistence.commands import enqueue, get_for_user
from backend.shared.persistence.repositories.config import UserConfig, load_config
from backend.shared.persistence.repositories.save_config import save_config

router = APIRouter()
configuration_service = ConfigurationService(
    load_config=load_config,
    save_config=save_config,
    validate_parameters=validate_parameters,
)
command_status_service = CommandStatusService(load_command=get_for_user)


class Control(BaseModel):
    action: Literal["start", "stop"]


class Configuration(UserConfig):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    daily_loss_limit: float = Field(100, ge=0)
    lot_size: float = Field(0.01, gt=0, le=100)
    symbols_enabled: list[str] = Field(default_factory=list, max_length=100)
    strategy_params: dict = Field(default_factory=dict)
    is_running: bool = False
    trading_mode: Literal["paper", "live"] = "live"
    trading_enabled: bool = False
    allow_live_trading: bool = False
    risk_per_trade: float = Field(0.01, gt=0, le=1)
    max_positions: int = Field(5, ge=1, le=100)
    max_drawdown_percent: float = Field(10, gt=0, le=100)


def command(kind, payload, email, key=None):
    try:
        return enqueue(kind, payload, email, key)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.post("/control", status_code=202)
@router.post("/api/control", status_code=202)
def control(
    body: Control,
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    return command(body.action, {}, email, key)


@router.get("/config")
@router.get("/api/config")
def configuration(email=Depends(verify_token)):
    return load_config()


@router.post("/config")
@router.post("/api/config")
def update_configuration(body: Configuration, email=Depends(verify_token)):
    try:
        return configuration_service.update(body)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.get("/api/commands/{identifier}")
def command_status(identifier: str, email=Depends(verify_token)):
    try:
        return command_status_service.get(identifier, email)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
