"""WebSocket protocol handling for the gateway market-data stream."""

from __future__ import annotations

import asyncio
import os
import secrets
from dataclasses import asdict

from fastapi import WebSocket, WebSocketDisconnect

from backend.brokers.mt5.gateway.streaming import TickClient, TickStream


async def serve_stream(websocket: WebSocket, stream: TickStream) -> None:
    """Serve one authenticated stream connection."""
    await websocket.accept()
    expected = os.environ.get("MT5_GATEWAY_TOKEN", "")
    supplied = stream_token(websocket)
    if len(expected) < 32 or not secrets.compare_digest(supplied, expected):
        await websocket.send_json({"type": "error", "detail": "Invalid gateway credentials"})
        await websocket.close(code=1008)
        return

    client: TickClient | None = None
    try:
        while True:
            try:
                message = await asyncio.wait_for(websocket.receive_json(), timeout=0.05)
            except TimeoutError:
                if client is not None:
                    await _send_ticks(websocket, client)
                continue
            action = message.get("action")
            symbols = stream_symbols(message)
            if action == "subscribe":
                if client is not None:
                    stream.unsubscribe(client)
                client = stream.subscribe(symbols)
                await websocket.send_json(
                    {"type": "snapshot", "items": [asdict(item) for item in client.drain()]}
                )
            elif action == "unsubscribe":
                if client is not None:
                    client.symbols.difference_update(symbols)
                await websocket.send_json({"type": "unsubscribed", "symbols": sorted(symbols)})
            else:
                await websocket.send_json({"type": "error", "detail": "Unknown stream action"})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        if client is not None:
            stream.unsubscribe(client)


async def _send_ticks(websocket: WebSocket, client: TickClient) -> None:
    for item in client.drain():
        await websocket.send_json({"type": "tick", **asdict(item)})


def stream_token(websocket: WebSocket) -> str:
    supplied = websocket.query_params.get("token", "")
    authorization = websocket.headers.get("authorization", "")
    return supplied or (
        authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
    )


def stream_symbols(message: dict) -> set[str]:
    return {
        symbol.strip()
        for symbol in message.get("symbols", [])
        if isinstance(symbol, str) and symbol.strip()
    }
