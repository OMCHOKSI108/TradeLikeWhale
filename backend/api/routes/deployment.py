"""Deploy / undeploy a strategy against the connected MT5 account.

Activation is deliberately split from selection: ``ON`` flips the worker's
execution gate for one strategy and symbol set, while ``OFF`` only stops new
entries. Closing open positions is a separate, explicit action so that turning
a strategy off never surprises a live position.
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from backend.api.auth import verify_token
from backend.api.routes.control import command
from backend.api.routes.strategies import strategy
from backend.services.deployment_service import DeploymentService
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config
from backend.shared.persistence.state import read_state

router = APIRouter()
deployment_service = DeploymentService(
    load_config=load_config,
    save_config=save_config,
    read_state=read_state,
    strategy_document=strategy,
    enqueue_command=command,
)


class DeployRequest(BaseModel):
    strategy: str = Field(min_length=1, max_length=80)
    symbols: list[str] = Field(min_length=1, max_length=100)


def _state() -> dict:
    return deployment_service.state()


@router.get("/deployment")
def deployment(email=Depends(verify_token)):
    return _state()


@router.post("/deployment/start", status_code=202)
def start(
    body: DeployRequest,
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    try:
        return deployment_service.start(body.strategy, body.symbols, email, key)
    except ValueError as error:
        status_code = 422 if "does not declare" in str(error) else 409
        raise HTTPException(status_code, str(error)) from error


@router.post("/deployment/stop", status_code=202)
def stop(
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    return deployment_service.stop(email, key)


@router.post("/deployment/flatten", status_code=202)
def flatten(
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    """Close every open position and stop trading (no instant re-entry)."""
    return deployment_service.flatten(email, key)
