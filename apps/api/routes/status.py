from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from apps.api.auth import verify_token
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.recent import get_recent_trades_db
from shared.persistence.state import read_state

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "service": "api", "trading_owner": "worker"}


@router.get("/ready")
def ready():
    from sqlalchemy import text

    from shared.persistence.database import SessionLocal

    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.get("/stats")
def stats(email=Depends(verify_token)):
    snapshot = read_state("worker", {})
    stamp = snapshot.get("updated_at")
    stale = not stamp or (datetime.now(UTC) - datetime.fromisoformat(stamp)).total_seconds() > 15
    return {
        "balance": 0,
        "equity": 0,
        "daily_pnl": 0,
        "active_trades": 0,
        "open_positions": [],
        "last_error": None,
        **snapshot,
        "running": bool(snapshot.get("running")) and not stale,
        "stale": stale,
        "history": get_recent_trades_db(50),
    }


@router.get("/risk/status")
@router.get("/api/risk-status")
def risk(response: Response, email=Depends(verify_token)):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    snapshot = stats(email)
    config = load_config()
    loss = abs(min(0, snapshot["daily_pnl"]))
    return {
        "daily_loss_limit": config.daily_loss_limit,
        "current_pnl": snapshot["daily_pnl"],
        "daily_loss": loss,
        "balance": snapshot["balance"],
        "equity": snapshot["equity"],
        "margin_level": snapshot.get("margin_level", 0),
        "risk_status": "limit_exceeded"
        if config.daily_sl_enabled and loss >= config.daily_loss_limit
        else "normal",
        "stale": snapshot["stale"],
        "max_drawdown": snapshot.get("drawdown", 0) * 100,
        "dashboard": {
            "daily_loss": loss,
            "daily_loss_limit": config.daily_loss_limit,
            "total_open_positions": snapshot["active_trades"],
            "total_margin_used": snapshot.get("margin", 0),
            "account_balance": snapshot["balance"],
            "account_equity": snapshot["equity"],
            "risk_level": "critical" if loss >= config.daily_loss_limit else "low",
        },
    }


class SizeRequest(BaseModel):
    symbol: str
    risk_percent: float = Field(gt=0, le=100)
    sl_distance: float = Field(gt=0, allow_inf_nan=False)


@router.post("/api/risk/position-size")
def position_size(body: SizeRequest, email=Depends(verify_token)):
    snapshot = stats(email)
    metadata = snapshot.get("symbol_metadata", {}).get(body.symbol)
    if not metadata or snapshot["stale"]:
        raise HTTPException(503, "Fresh broker symbol metadata is required")
    risk_amount = snapshot["equity"] * body.risk_percent / 100
    per_lot = body.sl_distance / metadata["tick_size"] * metadata["tick_value"]
    step = metadata["volume_step"]
    volume = min(metadata["volume_max"], int(risk_amount / per_lot / step) * step)
    return {
        "lot_size": volume if volume >= metadata["volume_min"] else 0,
        "risk_amount": risk_amount,
        "risk_percent": body.risk_percent,
    }


@router.get("/api/strategy/active")
def active_strategy(email=Depends(verify_token)):
    config = load_config()
    return {
        "active_strategy_name": config.active_strategy_name,
        "symbols": config.symbols_enabled,
        "parameters": config.strategy_params,
    }
