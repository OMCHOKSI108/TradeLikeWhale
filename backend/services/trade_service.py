"""Trade-command business logic; broker mutations remain worker-owned."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import uuid4

from backend.shared.persistence.commands import enqueue


def manual_order_payload(
    order: Mapping[str, Any], *, request_id: str | None = None
) -> dict[str, Any]:
    """Copy a validated manual order and attach its idempotency identifier."""
    return {**order, "request_id": request_id or str(uuid4())}


def queue_manual_order(
    order: Mapping[str, Any], email: str, *, request_id: str | None = None
) -> dict[str, Any]:
    """Queue a manual order for the trading worker; never call a broker."""
    return enqueue("manual-submit", manual_order_payload(order, request_id=request_id), email)
