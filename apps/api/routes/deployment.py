"""Deploy / undeploy a strategy against the connected MT5 account.

Activation is deliberately split from selection: ``ON`` flips the worker's
execution gate for one strategy and symbol set, while ``OFF`` only stops new
entries. Closing open positions is a separate, explicit action so that turning
a strategy off never surprises a live position.
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from apps.api.auth import verify_token
from apps.api.routes.control import command
from apps.api.routes.strategies import strategy
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import read_state

router = APIRouter()


class DeployRequest(BaseModel):
    strategy: str = Field(min_length=1, max_length=80)
    symbols: list[str] = Field(min_length=1, max_length=100)


def _state() -> dict:
    config = load_config()
    worker = read_state("worker", {})
    return {
        "strategy": config.active_strategy_name,
        "symbols": config.symbols_enabled,
        "trading_enabled": config.trading_enabled,
        "is_running": bool(worker.get("running", config.is_running)),
        "trading_mode": config.trading_mode,
        "allow_live_trading": config.allow_live_trading,
        "last_error": worker.get("last_error"),
    }


@router.get("/deployment")
def deployment(email=Depends(verify_token)):
    return _state()


@router.post("/deployment/start", status_code=202)
def start(
    body: DeployRequest,
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    document = strategy(body.strategy)
    declared = set(document["symbols"])
    selected = list(dict.fromkeys(body.symbols))
    unknown = [symbol for symbol in selected if symbol not in declared]
    if unknown:
        raise HTTPException(422, f"{body.strategy} does not declare {', '.join(unknown)}")

    config = load_config()
    if config.trading_mode != "live":
        raise HTTPException(409, "Switch execution mode to live before deploying")
    if not config.allow_live_trading:
        raise HTTPException(
            409,
            "Live trading is not authorized; enable live trading in settings first",
        )
    if config.is_running:
        same = (
            config.active_strategy_name == body.strategy
            and set(config.symbols_enabled) == set(selected)
        )
        if not same:
            raise HTTPException(
                409, "Stop the running deployment before changing strategy or symbols"
            )
        return {**_state(), "status": "already-running"}

    config.active_strategy_name = body.strategy
    config.symbols_enabled = selected
    config.trading_enabled = True
    config.strategy_params = {}
    save_config(config)
    queued = command("start", {}, email, key)
    return {"status": "queued", "command": queued, "deployment": _state()}


@router.post("/deployment/stop", status_code=202)
def stop(
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    config = load_config()
    config.trading_enabled = False
    save_config(config)
    queued = command("stop", {}, email, key)
    state = _state()
    state["trading_enabled"] = False
    return {"status": "queued", "command": queued, "deployment": state}


@router.post("/deployment/flatten", status_code=202)
def flatten(
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    """Close every open position and stop trading (no instant re-entry)."""
    config = load_config()
    config.trading_enabled = False
    save_config(config)
    queued = command("emergency-stop", {}, email, key)
    return {"status": "queued", "command": queued}
