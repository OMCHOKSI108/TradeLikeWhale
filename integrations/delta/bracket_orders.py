"""Safe Delta bracket-order lookup and edit payload construction."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def modify_bracket(
    request: Callable[..., Any],
    ticket: str,
    sl: float | None,
    tp: float | None,
) -> Any:
    """Resolve one open bracket for a product and update its protections."""
    try:
        product_id = int(ticket)
    except (TypeError, ValueError) as error:
        raise RuntimeError(f"Invalid Delta product ticket: {ticket}") from error

    orders = request(
        "GET", "/v2/orders", params={"product_ids": str(product_id)}, auth=True
    )
    if isinstance(orders, dict):
        orders = orders.get("data", [])
    candidates = [
        order for order in orders
        if order.get("bracket_order") is True
        and order.get("state") in {"open", "pending"}
        and int(order.get("product_id", -1)) == product_id
    ]
    if len(candidates) != 1:
        raise RuntimeError(
            f"Delta bracket mapping for product {product_id} is "
            f"{'missing' if not candidates else 'ambiguous'}"
        )

    order = candidates[0]
    payload: dict[str, Any] = {
        "id": int(order["id"]),
        "product_id": product_id,
        "bracket_stop_trigger_method": "last_traded_price",
    }
    if order.get("product_symbol"):
        payload["product_symbol"] = order["product_symbol"]
    if sl is not None:
        payload["bracket_stop_loss_price"] = str(sl)
    if tp is not None:
        payload["bracket_take_profit_price"] = str(tp)
    return request("PUT", "/v2/orders/bracket", payload=payload, auth=True)
