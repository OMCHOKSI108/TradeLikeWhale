"""Compatibility ownership map for the current public API surface."""

from __future__ import annotations

from typing import Final

_ROUTE_OWNERS: Final[tuple[tuple[str, str], ...]] = (
    ("/token", "apps.api.auth"),
    ("/control", "apps.api.routes.control"),
    ("/config", "apps.api.routes.control"),
    ("/api/commands/", "apps.api.routes.control"),
    ("/health", "apps.api.routes.status"),
    ("/ready", "apps.api.routes.status"),
    ("/stats", "apps.api.routes.status"),
    ("/risk/status", "apps.api.routes.status"),
    ("/api/risk-status", "apps.api.routes.status"),
    ("/api/risk/position-size", "apps.api.routes.status"),
    ("/api/strategy/active", "apps.api.routes.status"),
    ("/symbols", "apps.api.routes.symbols"),
    ("/api/symbols", "apps.api.routes.symbols"),
    ("/watchlist", "apps.api.routes.watchlist"),
    ("/api/watchlist", "apps.api.routes.watchlist"),
    ("/strategies", "apps.api.routes.strategies"),
    ("/api/strategies", "apps.api.routes.strategies"),
    ("/deployment", "apps.api.routes.deployment"),
    ("/api/deployment", "apps.api.routes.deployment"),
    ("/trade/", "apps.api.routes.positions"),
    ("/api/trades", "apps.api.routes.positions"),
    ("/api/emergency-stop", "apps.api.routes.positions"),
    ("/emergency-stop", "apps.api.routes.positions"),
    ("/api/history", "apps.api.routes.history"),
    ("/api/notifications", "apps.api.routes.notifications"),
    ("/research/", "apps.api.routes.research"),
    ("/api/research", "apps.api.routes.research"),
    ("/reports", "apps.api.routes.research"),
    ("/api/reports", "apps.api.routes.research"),
)


def owner_for_route(method: str, path: str) -> str | None:
    """Return the owning module for a method/path contract, if one is known."""
    del method
    for prefix, owner in _ROUTE_OWNERS:
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return owner
    return None
