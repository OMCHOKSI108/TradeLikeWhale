"""Value objects shared by the simple engine, runner and report."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backtester.simple.trades import SimpleTrade


@dataclass(frozen=True, slots=True)
class Contract:
    size: float
    point: float
    lot_min: float
    lot_step: float
    lot_max: float
    leverage: float
    quote_is_jpy: bool = False
    maintenance_margin_rate: float = 0.0
    maker_fee_rate: float = 0.0
    taker_fee_rate: float = 0.0
    gst_rate: float = 0.0


@dataclass(frozen=True, slots=True)
class EngineSettings:
    symbol: str
    timeframe: str
    strategy_id: str
    regime: str
    initial_balance: float
    sizing_mode: str
    lot: float
    risk_percent: float
    contract: Contract
    max_loss_per_trade: float = 0.0
    min_history: int = 200
    maintenance_margin_rate: float = 0.0


@dataclass(frozen=True, slots=True)
class PendingOrder:
    side: str
    sl_distance: float
    tp_distance: float
    signal_bar: int


@dataclass(slots=True)
class SimpleResult:
    trades: list[SimpleTrade]
    snapshots: list[dict[str, Any]]
    rejections: list[dict[str, Any]]
    signals: dict[str, int]
    liquidated: bool = False


__all__ = ["Contract", "EngineSettings", "PendingOrder", "SimpleResult"]
