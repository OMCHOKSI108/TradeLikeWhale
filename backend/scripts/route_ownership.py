"""Compatibility ownership map for the current public API surface."""

from __future__ import annotations

from typing import Final

_ROUTE_OWNERS: Final[tuple[tuple[str, str], ...]] = (
    ("/token", "backend.api.auth"),
    ("/control", "backend.api.routes.control"),
    ("/config", "backend.api.routes.control"),
    ("/api/commands/", "backend.api.routes.control"),
    ("/health", "backend.api.routes.status"),
    ("/ready", "backend.api.routes.status"),
    ("/stats", "backend.api.routes.status"),
    ("/risk/status", "backend.api.routes.status"),
    ("/api/risk-status", "backend.api.routes.status"),
    ("/api/risk/position-size", "backend.api.routes.status"),
    ("/api/strategy/active", "backend.api.routes.status"),
    ("/symbols", "backend.api.routes.symbols"),
    ("/api/symbols", "backend.api.routes.symbols"),
    ("/watchlist", "backend.api.routes.watchlist"),
    ("/api/watchlist", "backend.api.routes.watchlist"),
    ("/strategies", "backend.api.routes.strategies"),
    ("/api/strategies", "backend.api.routes.strategies"),
    ("/deployment", "backend.api.routes.deployment"),
    ("/api/deployment", "backend.api.routes.deployment"),
    ("/trade/", "backend.api.routes.positions"),
    ("/api/trades", "backend.api.routes.positions"),
    ("/api/emergency-stop", "backend.api.routes.positions"),
    ("/emergency-stop", "backend.api.routes.positions"),
    ("/api/history", "backend.api.routes.history"),
    ("/api/notifications", "backend.api.routes.notifications"),
    ("/research/", "backend.api.routes.research"),
    ("/api/research", "backend.api.routes.research"),
    ("/reports", "backend.api.routes.research"),
    ("/api/reports", "backend.api.routes.research"),
)


def owner_for_route(method: str, path: str) -> str | None:
    """Return the owning module for a method/path contract, if one is known."""
    del method
    for prefix, owner in _ROUTE_OWNERS:
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return owner
    return None
