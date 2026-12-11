"""Compatibility exports for the canonical backend trading contracts."""

from backend.core.contracts.trading import Broker, OrderIntent, OrderResult, Signal

__all__ = ["Broker", "OrderIntent", "OrderResult", "Signal"]
