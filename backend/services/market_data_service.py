"""Read-only market-data and symbol discovery service."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from backend.shared.persistence.state import read_state

DEFAULT_SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
VALID_SOURCES = ("mt5", "delta")


class MarketDataService:
    def __init__(self, read_state_fn: Callable[..., Any] = read_state) -> None:
        self._read_state = read_state_fn

    def active_source(self) -> str:
        source = self._read_state("market_data_source", "mt5")
        return source if source in VALID_SOURCES else "mt5"

    def symbols(self, source: str | None = None) -> list[str]:
        source = source or self.active_source()
        if source not in VALID_SOURCES:
            raise ValueError(f"Unsupported market-data source: {source}")
        snapshot = self._read_state("worker", {})
        snapshot = snapshot if isinstance(snapshot, dict) else {}
        metadata = snapshot.get("symbol_metadata", {})
        names = self._read_state(f"symbols:{source}", None)
        if names is None and source == "mt5":
            names = self._read_state(
                "symbols", list(metadata) if isinstance(metadata, dict) else []
            )
        if source == "delta" and (names is None or not names):
            return []
        if names is None or not names:
            return list(DEFAULT_SYMBOLS)
        return [name for name in names if isinstance(name, str)]

    def search(self, query: str = "", limit: int = 50, source: str | None = None) -> dict[str, Any]:
        needle = query.strip().upper()
        matched = [name for name in self.symbols(source) if not needle or needle in name.upper()]
        if needle:
            matched.sort(
                key=lambda name: (
                    name.upper() != needle,
                    not name.upper().startswith(needle),
                    name.upper(),
                )
            )
        limited = matched[:limit]
        return {
            "symbols": limited,
            "count": len(limited),
            "total_available": len(matched),
            "categories": {"Available": limited},
        }
