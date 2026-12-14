"""Authenticated backend WebSocket for shared live market data."""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.api.auth import service as auth_service
from backend.services.market_data_bus import DELTA_MARKET_DATA_CHANNEL, MarketDataBus
from backend.services.watchlist_service import WatchlistService

router = APIRouter()
bus = MarketDataBus()
watchlist = WatchlistService()


@router.websocket("/api/ws/market-data")
async def market_data(websocket: WebSocket) -> None:
    token = websocket.query_params.get("token", "")
    try:
        subject = auth_service.subject(token, websocket.app.state.jwt_secret)
        if not auth_service.active_subject(subject):
            raise ValueError("Unknown user")
    except ValueError:
        await websocket.close(code=1008)
        return

    if bus._client is None:
        await websocket.accept()
        await websocket.send_json({"type": "error", "detail": "Market-data bus unavailable"})
        await websocket.close(code=1011)
        return

    await websocket.accept()
    source = websocket.query_params.get("source", "delta")
    symbols = set(watchlist.pinned_symbols(source)) if source == "delta" else set()
    pubsub = bus._client.pubsub()
    pubsub.subscribe(DELTA_MARKET_DATA_CHANNEL)
    try:
        await _send_snapshot(websocket, symbols)
        while True:
            receive_task = asyncio.create_task(websocket.receive_text())
            redis_task = asyncio.create_task(
                asyncio.to_thread(pubsub.get_message, ignore_subscribe_messages=True, timeout=1)
            )
            done, pending = await asyncio.wait(
                {receive_task, redis_task}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            if receive_task in done:
                message = json.loads(receive_task.result())
                if message.get("action") == "subscribe":
                    symbols = {
                        symbol.strip()
                        for symbol in message.get("symbols", [])
                        if isinstance(symbol, str) and symbol.strip()
                    }
                    await _send_snapshot(websocket, symbols)
            if redis_task in done:
                message = redis_task.result()
                if message and message.get("data"):
                    payload = json.loads(message["data"])
                    if payload.get("symbol") in symbols:
                        await websocket.send_json({"type": "update", "item": payload})
    except (WebSocketDisconnect, asyncio.CancelledError, json.JSONDecodeError, KeyError):
        pass
    finally:
        pubsub.close()


async def _send_snapshot(websocket: WebSocket, symbols: set[str]) -> None:
    await websocket.send_json({"type": "snapshot", "items": bus.snapshot(symbols)})
