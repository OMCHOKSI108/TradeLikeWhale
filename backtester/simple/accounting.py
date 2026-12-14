"""Account equity and snapshot calculations for the simple engine."""

from __future__ import annotations

from typing import Any

from backtester.simple.ledger import OpenPosition, unrealized
from backtester.simple.models import EngineSettings


def equity(
    balance: float, position: OpenPosition | None, mark: float, settings: EngineSettings
) -> float:
    if position is None:
        return balance
    return balance + unrealized(position, mark, settings.contract) - position.funding


def snapshot(
    balance: float,
    position: OpenPosition | None,
    mark: float,
    time: str,
    bar: int,
    settings: EngineSettings,
) -> dict[str, Any]:
    account_equity = equity(balance, position, mark, settings)
    notional = position.quantity * settings.contract.size * mark if position else 0.0
    margin = (
        position.quantity
        * settings.contract.size
        * position.entry_fill
        / settings.contract.leverage
        if position
        else 0.0
    )
    return {
        "time": time,
        "bar": bar,
        "balance": round(balance, 8),
        "equity": round(account_equity, 8),
        "open_positions": 1 if position else 0,
        "exposure": round(notional / account_equity, 8) if account_equity > 0 else 0.0,
        "margin_usage": round(margin / account_equity, 8) if account_equity > 0 else 0.0,
    }


def liquidation_triggered(
    balance: float, position: OpenPosition | None, mark: float, settings: EngineSettings
) -> bool:
    """Return whether equity is zero or below configured maintenance margin."""
    if position is None:
        return balance <= 0
    account_equity = equity(balance, position, mark, settings)
    if account_equity <= 0:
        return True
    maintenance = (
        position.quantity * settings.contract.size * mark * settings.maintenance_margin_rate
    )
    return settings.maintenance_margin_rate > 0 and account_equity <= maintenance


__all__ = ["equity", "liquidation_triggered", "snapshot"]
