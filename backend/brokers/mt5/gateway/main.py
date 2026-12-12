"""Internal Windows gateway. Run one process next to one MT5 terminal."""

import os
import secrets
from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    WebSocket,
)
from pydantic import BaseModel, Field, field_validator

from backend.brokers.mt5.gateway import orders, reads
from backend.brokers.mt5.gateway.session import lock
from backend.brokers.mt5.gateway.streaming import TickStream
from backend.brokers.mt5.gateway.streaming_http import serve_stream
from backend.brokers.mt5.gateway.verification import verify_connection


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
    stop_loss_points: str = "0"
    take_profit_points: str = "0"
    price: str = "0"
    deviation: str = "0"

    # orders.py float()-parses these regardless of whether they arrive as a
    # string or a number; only the stricter str type was rejecting a bare
    # JSON number such as {"volume": 0.01} with a 422 before any MT5 call.
    @field_validator("volume", "stop_loss", "take_profit", "price", mode="before")
    @classmethod
    def _numbers_as_strings(cls, value):
        return str(value) if isinstance(value, (int, float)) else value


def create_app():
    app = FastAPI(title="TradeLikeWhale terminal adapter")
    app.state.tick_stream = TickStream()

    @app.get("/healthz")
    def healthz():
        """Liveness only: the gateway process is up and serving HTTP.

        Terminal connectivity is deliberately checked by /readyz and
        /diagnostics so a container without an MT5 terminal (CI, paper mode)
        reports healthy instead of flapping.
        """
        return {"status": "ok", "service": "mt5-gateway"}

    @app.get("/readyz")
    def readyz():
        try:
            return verify_connection()
        except Exception as error:
            raise HTTPException(503, str(error)) from error

    @app.get("/diagnostics")
    def diagnostics():
        try:
            result = verify_connection()
            available_symbols = reads.symbols()
            result["symbols_accessible"] = bool(available_symbols)
            diagnostic_symbol = os.getenv("MT5_DIAGNOSTIC_SYMBOL", "EURUSD")
            if diagnostic_symbol not in available_symbols and available_symbols:
                diagnostic_symbol = available_symbols[0]
            result["diagnostic_symbol"] = diagnostic_symbol
            result["historical_data_accessible"] = bool(
                available_symbols and reads.candles(diagnostic_symbol, "1hr")["bars"]
            )
            return result
        except Exception as error:
            raise HTTPException(503, str(error)) from error

    @app.websocket("/v1/stream")
    async def stream(websocket: WebSocket):
        """Authenticated subscription endpoint for the latest broker ticks."""
        await serve_stream(websocket, websocket.app.state.tick_stream)

    @app.get("/v1/stream/metrics", dependencies=[Depends(authenticate)])
    def stream_metrics():
        return app.state.tick_stream.metrics()

    protected = APIRouter(dependencies=[Depends(authenticate)])

    @protected.get("/v1/{operation}")
    def read(
        operation: str,
        symbol: str = "",
        timeframe: str = "1hr",
        request_id: str = "",
        symbols: str = "",
        start: datetime | None = None,
        end: datetime | None = None,
    ):
        try:
            with lock:
                if operation in {"account", "positions", "history", "symbols"}:
                    return getattr(reads, operation)()
                if operation == "metadata":
                    return reads.metadata(symbol)
                if operation == "candles" and timeframe in reads.TIMEFRAMES:
                    return reads.candles(symbol, timeframe, start=start, end=end)
                if operation == "quotes":
                    return reads.quotes([s for s in symbols.split(",") if s.strip()])
                if operation == "reconcile":
                    return orders.reconcile(request_id)
            raise HTTPException(404, "Unknown operation")
        except (ValueError, RuntimeError) as error:
            raise HTTPException(503, str(error)) from error

    @protected.post("/v1/submit")
    def submit(body: Order):
        try:
            return orders.submit(body.model_dump())
        except PermissionError as error:
            raise HTTPException(403, str(error)) from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @protected.post("/v1/{operation}")
    def mutation(operation: str, body: dict):
        if operation not in {"close", "modify"}:
            raise HTTPException(404, "Unknown operation")
        try:
            return orders.position_action(body, modify=operation == "modify")
        except PermissionError as error:
            raise HTTPException(403, str(error)) from error
        except (ValueError, RuntimeError) as error:
            raise HTTPException(422, str(error)) from error

    app.include_router(protected)
    return app
