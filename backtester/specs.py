"""Instrument contracts and symbol aliases for simulation-only runs."""

from __future__ import annotations

import re
from dataclasses import dataclass

from backend.core.strategies.parameters import TIMEFRAMES

LEGACY_SYMBOL = re.compile(r"^(BTC|ETH|XAU)USDm$", re.IGNORECASE)
ALIASES = {
    "BTCUSD": ("BTCUSD#", "BTCUSD"),
    "ETHUSD": ("ETHUSD#", "ETHUSD"),
    "XAUUSD": ("XAUUSD#", "XAUUSD"),
    "EURUSD": ("EURUSD",),
    "GBPUSD": ("GBPUSD",),
    "USDJPY": ("USDJPY",),
}


@dataclass(frozen=True, slots=True)
class SymbolSpec:
    contract_size: float = 1.0
    margin_rate: float = 0.01
    lot_step: float = 0.01
    lot_min: float = 0.01
    lot_max: float = 100.0
    spread_bps: float = 2.0
    commission_per_lot: float = 0.0


SPECS = {
    "BTCUSD": SymbolSpec(contract_size=1.0),
    "ETHUSD": SymbolSpec(contract_size=1.0),
    "XAUUSD": SymbolSpec(contract_size=100.0, spread_bps=1.0),
    # The repository's FX history and paper broker both use standard
    # 100,000-unit lots. Costs remain explicit in the selected profile.
    "EURUSD": SymbolSpec(contract_size=100_000.0),
    "GBPUSD": SymbolSpec(contract_size=100_000.0),
    "USDJPY": SymbolSpec(contract_size=100_000.0),
}
DELTA_ONLY_SYMBOLS = {"PAXGUSD", "XAUTUSD"}


def canonical_symbol(symbol: str) -> str:
    value = (symbol or "").strip().upper()
    if not value:
        raise ValueError("Symbol is required")
    if LEGACY_SYMBOL.match(value):
        raise ValueError("Retired symbol suffix is not supported; use BTCUSD/ETHUSD/XAUUSD")
    base = value.rstrip("#")
    if base not in SPECS and base not in DELTA_ONLY_SYMBOLS:
        raise ValueError(f"Unsupported backtest symbol: {symbol}")
    return base


def data_candidates(symbol: str) -> tuple[str, ...]:
    return ALIASES[canonical_symbol(symbol)]


def spec_for(symbol: str) -> SymbolSpec:
    return SPECS[canonical_symbol(symbol)]


def timeframe_seconds(timeframe: str) -> int:
    if timeframe not in TIMEFRAMES:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    return TIMEFRAMES[timeframe]
