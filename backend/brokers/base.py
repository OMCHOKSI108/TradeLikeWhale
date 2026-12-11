"""Compatibility broker contract during adapter relocation."""

from collections.abc import Mapping
from typing import Any, Literal

from backend.core.contracts.trading import Broker, OrderIntent, OrderResult


def normalize_order_result(
    request_id: str, payload: OrderResult | Mapping[str, Any]
) -> OrderResult:
    """Convert broker-specific order responses into the safe shared result states."""
    if isinstance(payload, OrderResult):
        return OrderResult(request_id, payload.status, payload.broker_order_id)

    raw_status = str(payload.get("status", "")).lower()
    state = str(payload.get("state", "")).lower()
    accepted_states = {"accepted", "open", "pending", "closed", "filled", "success"}
    rejected_states = {"rejected", "cancelled", "canceled", "failed", "error"}
    status: Literal["accepted", "rejected", "unknown"] = (
        "accepted"
        if raw_status in accepted_states or state in accepted_states
        else "rejected"
        if raw_status in rejected_states or state in rejected_states
        else "unknown"
    )
    broker_order_id = payload.get("broker_order_id", payload.get("order_id", payload.get("id")))
    return OrderResult(
        request_id, status, str(broker_order_id) if broker_order_id is not None else None
    )


__all__ = ["Broker", "OrderIntent", "OrderResult", "normalize_order_result"]
