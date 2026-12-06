from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from apps.api.auth import verify_token
from shared.persistence.commands import enqueue
from shared.persistence.database import SessionLocal
from shared.persistence.models.runtime import Command
from shared.persistence.repositories.config import UserConfig, load_config
from shared.persistence.repositories.save_config import save_config

router = APIRouter()


class Control(BaseModel):
    action: Literal["start", "stop"]


class Configuration(UserConfig):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    daily_loss_limit: float = Field(100, ge=0)
    lot_size: float = Field(0.01, gt=0, le=100)
    symbols_enabled: list[str] = Field(default_factory=list, max_length=100)
    strategy_params: dict = Field(default_factory=dict)
    is_running: bool = False


def command(kind, payload, email, key=None):
    try:
        return enqueue(kind, payload, email, key)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.post("/control", status_code=202)
def control(
    body: Control,
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    return command(body.action, {}, email, key)


@router.get("/config")
def configuration(email=Depends(verify_token)):
    return load_config()


@router.post("/config")
def update_configuration(body: Configuration, email=Depends(verify_token)):
    from core.strategies.parameters import validate_parameters

    try:
        for value in body.strategy_params.values():
            if isinstance(value, dict):
                validate_parameters(value)
        validate_parameters(
            {k: v for k, v in body.strategy_params.items() if not isinstance(v, dict)}
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    current = load_config()
    body.active_strategy_name = current.active_strategy_name
    body.is_running = current.is_running
    save_config(body)
    return body


@router.get("/api/commands/{identifier}")
def command_status(identifier: str, email=Depends(verify_token)):
    with SessionLocal() as db:
        row = db.get(Command, identifier)
        if row is None or row.user_email != email:
            raise HTTPException(404, "Command not found")
        return {"id": row.id, "status": row.status, "result": row.result}
