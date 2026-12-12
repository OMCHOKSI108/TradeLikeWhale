"""Fill pricing and position opening for the simple engine."""

from __future__ import annotations

from backtester.simple.costs import CostProfile
from backtester.simple.ledger import OpenPosition, usd_factor
from backtester.simple.models import EngineSettings
from backtester.simple.stops import initial_levels
from backtester.sizing import fixed_volume, risk_volume


def mark_price(side: str, close: float, costs: CostProfile) -> float:
    """Liquidation-side mark: bid for a long, ask for a short."""
    half = costs.half_spread(close)
    return close - half if side == "BUY" else close + half


def volume_for(settings: EngineSettings, equity: float, stop: float) -> float:
    contract = settings.contract
    common = {
        "step": contract.lot_step,
        "minimum": contract.lot_min,
        "maximum": contract.lot_max,
    }
    if settings.sizing_mode == "risk_percent":
        return risk_volume(equity, settings.risk_percent / 100.0, stop, contract.size, **common)
    return fixed_volume(settings.lot, **common)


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
        entry_commission=costs.commission(volume),
        entry_spread=costs.spread_cost(raw_price, volume, contract.size) * factor,
        entry_slippage=costs.slippage_cost(raw_price, volume, contract.size) * factor,
        funding_last=time,
    )


__all__ = ["mark_price", "open_position", "volume_for"]
