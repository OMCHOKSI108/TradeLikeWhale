from fastapi import APIRouter, Body, Depends, Header, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.api.auth import verify_token
from backend.api.routes.control import command
from backend.services.trade_service import queue_manual_order
from backend.shared.persistence.state import read_state

router = APIRouter()


class Ticket(BaseModel):
    ticket: int = Field(gt=0)


class Stops(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    sl: float | None = Field(None, gt=0)
    tp: float | None = Field(None, gt=0)


class ManualOrder(BaseModel):
    symbol: str = Field(min_length=1, max_length=80)
    action: str = Field(pattern="^(BUY|SELL)$")
    volume: float = Field(gt=0, le=100)
    stop_loss: float = Field(default=0, ge=0)
    take_profit: float = Field(default=0, ge=0)
    stop_loss_points: float = Field(default=0, ge=0)
    take_profit_points: float = Field(default=0, ge=0)
    risk_percent: float = Field(default=1.0, ge=0, le=100)
    price: float = Field(default=0, ge=0)


@router.post("/api/trades/order", status_code=202)
def manual_order(body: ManualOrder, email=Depends(verify_token)):
    return queue_manual_order(body.model_dump(), email)


@router.get("/api/trades")
def positions(response: Response, email=Depends(verify_token)):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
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
