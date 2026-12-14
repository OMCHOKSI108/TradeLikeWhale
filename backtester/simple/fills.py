"""Fill pricing and position opening for the simple engine."""

from __future__ import annotations

from typing import Any

from backtester.simple.costs import CostProfile
from backtester.simple.ledger import OpenPosition, usd_factor
from backtester.simple.models import EngineSettings, PendingOrder, entry_blocked_by_weekday
from backtester.simple.stops import initial_levels
from backtester.sizing import clamp_volume, fixed_volume, risk_volume


def mark_price(side: str, close: float, costs: CostProfile) -> float:
    """Liquidation-side mark: bid for a long, ask for a short."""
    half = costs.half_spread(close)
    return close - half if side == "BUY" else close + half


def _stop_loss_per_unit(
    *,
    settings: EngineSettings,
    stop: float,
    entry_price: float,
    side: str,
    costs: CostProfile,
) -> float:
    """Estimate realized loss for one unit at the strategy's stop."""
    contract = settings.contract
    stop_price, _ = initial_levels(side, entry_price, stop, 0.0)
    exit_fill = costs.fill_price(side, stop_price, entering=False)
    direction = 1.0 if side == "BUY" else -1.0
    entry_factor = usd_factor(contract, entry_price)
    exit_factor = usd_factor(contract, exit_fill)
    entry_fee = costs.trade_fee(entry_price, 1.0, contract.size, account_factor=entry_factor)
    exit_fee = costs.trade_fee(exit_fill, 1.0, contract.size, account_factor=exit_factor)
    gross_fill = (exit_fill - entry_price) * direction * contract.size * exit_factor
    return max(0.0, -gross_fill + entry_fee.total + exit_fee.total)


def volume_for(
    settings: EngineSettings,
    equity: float,
    stop: float,
    costs: CostProfile | None = None,
    *,
    entry_price: float | None = None,
    side: str = "BUY",
) -> float:
    contract = settings.contract
    common = {
        "step": contract.lot_step,
        "minimum": contract.lot_min,
        "maximum": contract.lot_max,
    }
    if settings.sizing_mode == "risk_percent":
        requested = risk_volume(
            equity, settings.risk_percent / 100.0, stop, contract.size, **common
        )
    else:
        requested = fixed_volume(settings.lot, **common)
    if requested <= 0 or settings.max_loss_per_trade <= 0:
        return requested
    if entry_price is None or costs is None:
        loss_per_unit = stop * contract.size * usd_factor(contract, entry_price or 1.0)
    else:
        loss_per_unit = _stop_loss_per_unit(
            settings=settings,
            stop=stop,
            entry_price=entry_price,
            side=side,
            costs=costs,
        )
    if loss_per_unit <= 0:
        return requested
    capped = clamp_volume(
        settings.max_loss_per_trade / loss_per_unit,
        step=contract.lot_step,
        minimum=contract.lot_min,
        maximum=contract.lot_max,
    )
    return min(requested, capped) if capped > 0 else 0.0


def open_position(
    *,
    side: str,
    raw_price: float,
    fill: float,
    volume: float,
    time: str,
    bar: int,
    sl_distance: float,
    tp_distance: float,
    costs: CostProfile,
    settings: EngineSettings,
) -> OpenPosition:
    sl, tp = initial_levels(side, fill, sl_distance, tp_distance)
    contract = settings.contract
    factor = usd_factor(contract, fill)
    entry_fee = costs.trade_fee(
        fill,
        volume,
        contract.size,
        account_factor=factor,
    )
    return OpenPosition(
        side=side,
        quantity=volume,
        entry_raw=raw_price,
        entry_fill=fill,
        entry_time=time,
        entry_bar=bar,
        sl=sl,
        tp=tp,
        risk=sl_distance,
        entry_commission=entry_fee.base,
        entry_gst=entry_fee.gst,
        entry_spread=costs.spread_cost(raw_price, volume, contract.size) * factor,
        entry_slippage=costs.slippage_cost(raw_price, volume, contract.size) * factor,
        funding_last=time,
    )


def fill_pending_order(
    pending: PendingOrder,
    *,
    ts: Any,
    open_: float,
    time: str,
    bar: int,
    balance: float,
    costs: CostProfile,
    settings: EngineSettings,
) -> tuple[OpenPosition | None, float, str | None]:
    """Attempt to open a queued order at bar open, returning rejection reason if blocked."""
    if entry_blocked_by_weekday(ts, settings.no_trade_weekdays):
        return None, balance, "weekend_no_trade"
    fill = costs.fill_price(pending.side, open_, entering=True)
    volume = volume_for(
        settings, balance, pending.sl_distance, costs, entry_price=fill, side=pending.side
    )
    margin = (
        volume
        * settings.contract.size
        * fill
        / settings.contract.leverage
        * usd_factor(settings.contract, fill)
        if volume > 0
        else 0.0
    )
    if volume <= 0:
        return None, balance, "volume_below_minimum"
    if margin > balance:
        return None, balance, "insufficient_margin"
    position = open_position(
        side=pending.side,
        raw_price=open_,
        fill=fill,
        volume=volume,
        time=time,
        bar=bar,
        sl_distance=pending.sl_distance,
        tp_distance=pending.tp_distance,
        costs=costs,
        settings=settings,
    )
    return position, balance - position.entry_commission - position.entry_gst, None


__all__ = ["fill_pending_order", "mark_price", "open_position", "volume_for"]
