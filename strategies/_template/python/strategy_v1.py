"""Template for a broker-agnostic closed-candle strategy implementation."""

from __future__ import annotations

from typing import Any


def decide(candles: Any, parameters: dict[str, Any]) -> dict[str, Any] | None:
    """Return a signal for closed candles; replace this body in a new strategy."""
    del candles, parameters
    raise NotImplementedError("Implement decide() before enabling this strategy")
