"""One reconnecting Delta public WebSocket stream per worker process."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from collections.abc import Callable
from typing import Any

from backend.brokers.delta.stream_cache import (
    PUBLIC_CHANNELS,
    DeltaMarketData,
    DeltaMarketDataCache,
)

logger = logging.getLogger(__name__)


def subscription_message(symbols: set[str]) -> dict[str, Any]:
    ordered = sorted(symbol for symbol in symbols if symbol.strip())
    return {
        "type": "subscribe",
        "payload": {
            "channels": [{"name": channel, "symbols": ordered} for channel in PUBLIC_CHANNELS]
        },
    }


class DeltaPublicStream:
    def __init__(
        self,
        on_message: Callable[[dict[str, Any]], None],
        *,
        url: str = "wss://public-socket.india.delta.exchange",
        connector=None,
    ) -> None:
        if connector is None:
            from websockets.asyncio.client import connect

            connector = connect
        self._on_message, self._url, self._connector = on_message, url, connector
        self._symbols: set[str] = set()
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._commands: asyncio.Queue[set[str]] | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._status = "DISCONNECTED"
        self.reconnect_count = 0

    @property
    def status(self) -> str:
        with self._lock:
            return self._status

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run_thread, name="delta-public-stream", daemon=True
        )
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._wake)
        if self._thread:
            self._thread.join(timeout)
        self._set_status("DISCONNECTED")

    def set_symbols(self, symbols: set[str]) -> None:
        cleaned = {
            symbol.strip() for symbol in symbols if isinstance(symbol, str) and symbol.strip()
        }
        with self._lock:
            self._symbols = cleaned
        if self._loop and self._loop.is_running() and self._commands is not None:
            self._loop.call_soon_threadsafe(self._commands.put_nowait, cleaned)

    def _run_thread(self) -> None:
        asyncio.run(self._run())

    async def _run(self) -> None:
        self._loop, self._commands = asyncio.get_running_loop(), asyncio.Queue()
        delay = 1.0
        try:
            while not self._stop.is_set():
                with self._lock:
                    symbols = set(self._symbols)
                if not symbols:
                    self._set_status("DISCONNECTED")
                    await asyncio.sleep(0.25)
                    continue
                try:
                    self._set_status("CONNECTING" if self.reconnect_count == 0 else "RECONNECTING")
                    async with self._connector(
                        self._url, ping_interval=20, ping_timeout=20, close_timeout=5
                    ) as socket:
                        await socket.send(json.dumps(subscription_message(symbols)))
                        self._set_status("LIVE")
                        delay = 1.0
                        await self._connected_loop(socket, symbols)
                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    self.reconnect_count += 1
                    self._set_status("ERROR")
                    logger.warning("Delta public stream disconnected: %s", error)
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 30.0)
        finally:
            self._loop, self._commands = None, None

    async def _connected_loop(self, socket, symbols: set[str]) -> None:
        while not self._stop.is_set():
            try:
                raw = await asyncio.wait_for(socket.recv(), timeout=0.25)
                message = json.loads(raw) if isinstance(raw, str) else raw
                if isinstance(message, dict):
                    self._on_message(message)
            except TimeoutError:
                pass
            while self._commands is not None and not self._commands.empty():
                desired = await self._commands.get()
                if desired == symbols:
                    continue
                if symbols:
                    await socket.send(json.dumps(_subscription_change("unsubscribe", symbols)))
                symbols = desired
                if symbols:
                    await socket.send(json.dumps(subscription_message(symbols)))

    def _wake(self) -> None:
        if self._commands is not None:
            self._commands.put_nowait(set())

    def _set_status(self, status: str) -> None:
        with self._lock:
            self._status = status


def _subscription_change(action: str, symbols: set[str]) -> dict[str, Any]:
    return {
        "type": action,
        "payload": {
            "channels": [
                {"name": channel, "symbols": sorted(symbols)} for channel in PUBLIC_CHANNELS
            ]
        },
    }


__all__ = ["DeltaMarketData", "DeltaMarketDataCache", "DeltaPublicStream", "subscription_message"]
