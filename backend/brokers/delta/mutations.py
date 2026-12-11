"""Normalized Delta position mutation operations."""

from __future__ import annotations

import time
from typing import Any

import httpx

from backend.brokers.base import OrderResult
from backend.brokers.delta.bracket_orders import modify_bracket


def close_position(broker: Any, ticket: str) -> OrderResult:
    position = next((p for p in broker.positions() if str(p["ticket"]) == str(ticket)), None)
    if not position:
        return OrderResult(str(ticket), "rejected")
    product = broker._product(position["symbol"])
    request_id = f"close-{ticket}-{int(time.time())}"[:32]
    try:
        result = broker._request(
            "POST",
            "/v2/orders",
            payload={
                "product_id": product["id"],
                "product_symbol": position["symbol"],
                "size": int(position["volume"]),
                "side": "sell" if position["type"] == "BUY" else "buy",
                "order_type": "market_order",
                "reduce_only": True,
                "time_in_force": "ioc",
                "client_order_id": request_id,
            },
            auth=True,
        )
        return OrderResult(request_id, "accepted", str(result.get("id", request_id)))
    except (httpx.TimeoutException, httpx.NetworkError):
        return OrderResult(request_id, "unknown")


def modify_position(broker: Any, ticket: str, sl: float | None, tp: float | None) -> OrderResult:
    try:
        modify_bracket(broker._request, ticket, sl, tp)
        return OrderResult(str(ticket), "accepted", str(ticket))
    except (httpx.TimeoutException, httpx.NetworkError):
        return OrderResult(str(ticket), "unknown")
