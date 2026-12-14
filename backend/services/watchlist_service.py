"""Watchlist validation and state-backed quote shaping."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from backend.shared.persistence.state import read_state, write_state

DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]
DEFAULT_DELTA_WATCHLIST = [
    "BTCUSD",
    "ETHUSD",
    "XAUTUSD",
    "PAXGUSD",
    "SOLUSD",
    "XRPUSD",
    "DOGEUSD",
    "ADAUSD",
    "BNBUSD",
    "AVAXUSD",
]
DEFAULT_WATCHLIST_BY_SOURCE = {"mt5": DEFAULT_WATCHLIST, "delta": DEFAULT_DELTA_WATCHLIST}
SYMBOL_RE = re.compile(r"^[A-Za-z0-9#._+\-\s]{1,64}$")
MAX_WATCHLIST = 30
VALID_SOURCES = ("mt5", "delta")


class WatchlistService:
    def __init__(
        self,
        read_state: Callable[..., Any] = read_state,
        write_state: Callable[..., Any] = write_state,
        live_snapshot: Callable[[set[str]], list[dict[str, Any]]] | None = None,
    ) -> None:
        self._read_state = read_state
        self._write_state = write_state
        self._live_snapshot = live_snapshot

    def active_source(self) -> str:
        source = self._read_state("market_data_source", "mt5")
        return source if source in VALID_SOURCES else "mt5"

    def _source(self, source: str | None) -> str:
        selected = source or self.active_source()
        if selected not in VALID_SOURCES:
            raise ValueError(f"Unsupported market-data source: {selected}")
        return selected

    def _symbols_for_source(self, source: str) -> list[str] | None:
        names = self._read_state(f"symbols:{source}", None)
        if isinstance(names, list):
            return [name for name in names if isinstance(name, str)]
        return None

    def _validate_available(self, symbols: list[str], source: str) -> None:
        available = self._symbols_for_source(source)
        if available is not None:
            if source == "delta":
                available = list(dict.fromkeys([*available, *DEFAULT_DELTA_WATCHLIST]))
            unknown = [symbol for symbol in symbols if symbol not in available]
            if unknown:
                raise ValueError(f"Symbol {unknown[0]} is not available for {source}")

    @staticmethod
    def validate_symbol(value: str) -> str:
        cleaned = value.strip()
        if not cleaned or ".." in cleaned or not SYMBOL_RE.match(cleaned):
            raise ValueError("Invalid symbol name")
        return cleaned

    def normalize_symbols(self, values: list[str]) -> list[str]:
        if not 1 <= len(values) <= MAX_WATCHLIST:
            raise ValueError(f"Watchlist supports 1-{MAX_WATCHLIST} symbols")
        return list(dict.fromkeys(self.validate_symbol(item) for item in values))

    def pinned_symbols(self, source: str | None = None) -> list[str]:
        selected = self._source(source)
        state = self._read_state(f"watchlist:{selected}", None)
        if state is None and selected == "mt5":
            state = self._read_state("watchlist", {})
        if isinstance(state, dict) and isinstance(state.get("symbols"), list):
            return [s for s in state["symbols"] if isinstance(s, str) and s.strip()]
        return list(DEFAULT_WATCHLIST_BY_SOURCE[selected])

    def response(self, source: str | None = None) -> dict[str, Any]:
        selected = self._source(source)
        symbols = self.pinned_symbols(selected)
        quotes = self._read_state(f"watchlist_quotes:{selected}", None)
        if quotes is None and selected == "mt5":
            quotes = self._read_state("watchlist_quotes", {})
        quotes = quotes if isinstance(quotes, dict) else {}
        stamp = quotes.get("updated_at")
        stale = True
        if stamp:
            try:
                stale = (datetime.now(UTC) - datetime.fromisoformat(stamp)).total_seconds() > 15
            except ValueError:
                stale = True
        by_symbol = {
            item["symbol"]: item
            for item in quotes.get("items", [])
            if isinstance(item, dict) and "symbol" in item
        }
        live_updated_at = None
        if selected == "delta" and self._live_snapshot is not None:
            for item in self._live_snapshot(set(symbols)):
                converted = _live_quote(item)
                if converted is not None:
                    by_symbol[converted["symbol"]] = converted
                    live_updated_at = max(live_updated_at or "", item.get("updated_at") or "")
            if live_updated_at:
                stamp = live_updated_at
                stale = False
        return {
            "symbols": symbols,
            "source": selected,
            "items": [by_symbol.get(sym, {"symbol": sym, "available": False}) for sym in symbols],
            "stale": stale,
            "updated_at": stamp,
            "mode": quotes.get("mode"),
            "error": quotes.get("error"),
        }

    def replace(self, symbols: list[str], source: str | None = None) -> None:
        selected = self._source(source)
        normalized = self.normalize_symbols(symbols)
        self._validate_available(normalized, selected)
        self._write_state(f"watchlist:{selected}", {"symbols": normalized})

    def add(self, symbol: str, source: str | None = None) -> None:
        selected = self._source(source)
        symbols = self.pinned_symbols(selected)
        symbol = self.validate_symbol(symbol)
        self._validate_available([symbol], selected)
        if symbol not in symbols:
            if len(symbols) >= MAX_WATCHLIST:
                raise ValueError(f"Watchlist supports at most {MAX_WATCHLIST} symbols")
            symbols.append(symbol)
            self._write_state(f"watchlist:{selected}", {"symbols": symbols})

    def remove(self, symbol: str, source: str | None = None) -> None:
        selected = self._source(source)
        target = self.validate_symbol(symbol)
        self._write_state(
            f"watchlist:{selected}",
            {"symbols": [s for s in self.pinned_symbols(selected) if s != target]},
        )


def _live_quote(item: dict[str, Any]) -> dict[str, Any] | None:
    symbol = item.get("symbol")
    if not isinstance(symbol, str) or not symbol:
        return None
    values: dict[str, Any] = {
        "symbol": symbol,
        "broker_symbol": symbol,
        "available": item.get("status") == "LIVE",
        "bid": _number(item.get("bid")),
        "ask": _number(item.get("ask")),
        "price": _number(item.get("last_price")),
        "spread": _number(item.get("spread")),
        "change": _number(item.get("day_change")),
        "change_percent": _number(item.get("day_change_percent")),
        "high_24h": _number(item.get("high_24h")),
        "low_24h": _number(item.get("low_24h")),
        "volume": _number(item.get("volume_24h")),
        "market_open": item.get("status") == "LIVE",
    }
    values["updated_at"] = item.get("updated_at")
    return values


def _number(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None
