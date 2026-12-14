"""Fill pricing and position opening for the simple engine."""

from __future__ import annotations

from backtester.simple.costs import CostProfile
from backtester.simple.ledger import OpenPosition, usd_factor
from backtester.simple.models import EngineSettings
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
    exit_fee = costs.trade_fee(stop_price, 1.0, contract.size, account_factor=exit_factor)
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
        raw_price,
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


__all__ = ["mark_price", "open_position", "volume_for"]
