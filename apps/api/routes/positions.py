from fastapi import APIRouter, Body, Depends, Header
from pydantic import BaseModel, ConfigDict, Field

from apps.api.auth import verify_token
from apps.api.routes.control import command
from shared.persistence.state import read_state

router = APIRouter()


class Ticket(BaseModel):
    ticket: int = Field(gt=0)


class Stops(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    sl: float | None = Field(None, gt=0)
    tp: float | None = Field(None, gt=0)


@router.get("/api/trades")
def positions(email=Depends(verify_token)):
    snapshot = read_state("worker", {})
    return {"trades": [dict(p, type=p["type"].lower()) for p in snapshot.get("open_positions", [])]}


@router.post("/trade/close", status_code=202)
def close(
    body: Ticket,
    email=Depends(verify_token),
    key: str | None = Header(None, alias="Idempotency-Key"),
):
    return command("close", body.model_dump(), email, key)


@router.post("/api/trades/{ticket}/close", status_code=202)
def close_alias(ticket: int, email=Depends(verify_token)):
    return close(Ticket(ticket=ticket), email, None)


@router.post("/trade/close-all", status_code=202)
@router.post("/api/trades/close-all", status_code=202)
def close_all(email=Depends(verify_token)):
    return command("close-all", {}, email)


@router.post("/trade/modify/{ticket}", status_code=202)
def modify(
    ticket: int, sl: float | None = None, tp: float | None = None, email=Depends(verify_token)
):
    body = Stops(sl=sl, tp=tp)
    return command("modify", {"ticket": ticket, **body.model_dump()}, email)


@router.post("/api/trades/{ticket}/modify", status_code=202)
def modify_alias(ticket: int, body: Stops = Body(), email=Depends(verify_token)):
    return modify(ticket, body.sl, body.tp, email)


@router.post("/emergency-stop", status_code=202)
@router.post("/api/emergency-stop", status_code=202)
def emergency_stop(email=Depends(verify_token)):
    return command("emergency-stop", {}, email)
