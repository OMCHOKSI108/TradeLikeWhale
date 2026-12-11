"""Simulation records owned by the deterministic backtest engine."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Position:
    ticket: int
    symbol: str
    side: str
    volume: float
    entry_price: float
    entry_time: str
    entry_bar: int
    sl: float
    tp: float
    contract_size: float
    margin: float
    entry_commission: float
    entry_spread: float
    entry_slippage: float
    strategy: str
    funding_cost: float = 0.0
    funding_last_time: str = ""


@dataclass(slots=True)
class Trade:
    ticket: int
    symbol: str
    side: str
    volume: float
    entry_price: float
    exit_price: float
    entry_time: str
    exit_time: str
    entry_bar: int
    exit_bar: int
    sl: float
    tp: float
    gross_pnl: float
    pnl: float
    commission: float
    spread_cost: float
    slippage_cost: float
    funding_cost: float
    exit_reason: str
    strategy: str
