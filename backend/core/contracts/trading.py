"""Broker-neutral boundaries. Strategies describe intent; only execution submits it."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class Signal:
    strategy_id: str
    symbol: str
    bar_time: datetime
    action: Literal["BUY", "SELL", "HOLD"]
    score: float


@dataclass(frozen=True, slots=True)
class OrderIntent:
    request_id: str
    strategy_id: str
    symbol: str
    action: Literal["BUY", "SELL"]
    volume: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    stop_loss_points: Decimal = Decimal("0")
    take_profit_points: Decimal = Decimal("0")
    price: Decimal = Decimal("0")  # 0 = market order; otherwise a pending order at this price


@dataclass(frozen=True, slots=True)
class OrderResult:
    request_id: str
    status: Literal["accepted", "rejected", "unknown"]
    broker_order_id: str | None = None


@runtime_checkable
class Broker(Protocol):
    """Broker-neutral operations used by services and the trading worker."""

    name: str

    def account_id(self) -> str: ...

    def account(self) -> dict[str, float]: ...

    def symbols(self) -> list[str]: ...

    def metadata(self, symbol: str) -> dict[str, Any]: ...

    def symbol_info(self, symbol: str) -> dict[str, Any]: ...

    def submit(self, intent: OrderIntent) -> OrderResult: ...

    def place(self, intent: OrderIntent) -> OrderResult: ...

    def reconcile(self, request_id: str) -> OrderResult: ...

    def positions(self) -> list[dict[str, Any]]: ...

    def modify(self, ticket: str, sl: float | None, tp: float | None) -> OrderResult: ...

    def close(self, ticket: str) -> OrderResult: ...
