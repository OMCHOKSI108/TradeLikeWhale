"""Broker-neutral boundaries. Strategies describe intent; only execution submits it."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, Protocol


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


class Broker(Protocol):
    """Implementations must reconcile unknown outcomes before any resubmission."""

    def account_id(self) -> str: ...

    def submit(self, intent: OrderIntent) -> OrderResult: ...

    def reconcile(self, request_id: str) -> OrderResult: ...
