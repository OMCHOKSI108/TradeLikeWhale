"""Internal Windows gateway. Run one process next to one MT5 terminal."""

import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from integrations.mt5.gateway import orders, reads
from integrations.mt5.gateway.session import lock


def authenticate(authorization: str = Header()):
    expected = os.environ.get("MT5_GATEWAY_TOKEN", "")
    if len(expected) < 32 or not secrets.compare_digest(authorization, f"Bearer {expected}"):
        raise HTTPException(401, "Invalid gateway credentials")


class Order(BaseModel):
    request_id: str = Field(min_length=1, max_length=64)
    strategy_id: str
    symbol: str = Field(min_length=1, max_length=80)
    action: str
    volume: str
    stop_loss: str
    take_profit: str


def create_app():
    app = FastAPI(title="TradeLikeWhale terminal adapter", dependencies=[Depends(authenticate)])

    @app.get("/v1/{operation}")
    def read(operation: str, symbol: str = "", timeframe: str = "1hr", request_id: str = ""):
        try:
            with lock:
                if operation in {"account", "positions", "history", "symbols"}:
                    return getattr(reads, operation)()
                if operation == "metadata":
                    return reads.metadata(symbol)
                if operation == "candles" and timeframe in reads.TIMEFRAMES:
                    return reads.candles(symbol, timeframe)
                if operation == "reconcile":
                    return orders.reconcile(request_id)
            raise HTTPException(404, "Unknown operation")
        except (ValueError, RuntimeError) as error:
            raise HTTPException(503, str(error)) from error

    @app.post("/v1/submit")
    def submit(body: Order):
        try:
            return orders.submit(body.model_dump())
        except PermissionError as error:
            raise HTTPException(403, str(error)) from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.post("/v1/{operation}")
    def mutation(operation: str, body: dict):
        if operation not in {"close", "modify"}:
            raise HTTPException(404, "Unknown operation")
        try:
            return orders.position_action(body, modify=operation == "modify")
        except PermissionError as error:
            raise HTTPException(403, str(error)) from error
        except (ValueError, RuntimeError) as error:
            raise HTTPException(422, str(error)) from error

    return app
