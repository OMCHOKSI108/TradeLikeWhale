"""Lot sizing used by the trendline simulator (mirrors the EA).

``size_position`` is the legacy fractional sizer that produced the historical
stored runs. ``size_exact`` is the live-account sizer (lot step, min-lot
guardrail, commission in the risk). Execution picks one based on
``params.exact_lot_sizing`` so old reports stay reproducible.
"""

import math

from strategies.TrendlineBreakTrendVol.python import broker
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


def normalize_lots(lots: float, params: TrendlineParams) -> float:
    step = params.lot_step
    lots = math.floor(lots / step) * step
    lots = max(params.lot_min, min(params.lot_max, lots))
    return round(lots, 2)


def size_position(entry: float, sl: float, balance: float, params: TrendlineParams) -> float:
    if params.max_loss_per_trade > 0:
        loss_per_lot = broker.max_loss_cost_per_lot(entry, sl, params)
        raw = params.max_loss_per_trade / loss_per_lot if loss_per_lot > 0 else 0.0
        if raw < params.lot_min:
            return 0.0
        return normalize_lots(raw, params)
    if not params.use_risk:
        return normalize_lots(params.fixed_lot, params)
    distance = abs(entry - sl)
    loss_per_lot = distance * params.contract_size
    if loss_per_lot <= 0:
        return 0.0
    risk_money = balance * params.risk_percent / 100.0
    return normalize_lots(risk_money / loss_per_lot, params)


def size_exact(entry: float, sl: float, equity: float, params: TrendlineParams) -> broker.Sizing:
    """Live-account sizer: never over-risk a $200 account with the min lot."""
    return broker.size_lot(entry, sl, equity, params)


__all__ = ["normalize_lots", "size_exact", "size_position"]
