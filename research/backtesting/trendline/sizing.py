"""Lot sizing used by the trendline simulator (mirrors the EA)."""

import math

from research.backtesting.trendline.params import TrendlineParams


def normalize_lots(lots: float, params: TrendlineParams) -> float:
    step = params.lot_step
    lots = math.floor(lots / step) * step
    lots = max(params.lot_min, min(params.lot_max, lots))
    return round(lots, 2)


def size_position(entry: float, sl: float, balance: float, params: TrendlineParams) -> float:
    if not params.use_risk:
        return normalize_lots(params.fixed_lot, params)
    distance = abs(entry - sl)
    loss_per_lot = distance * params.contract_size
    if loss_per_lot <= 0:
        return 0.0
    risk_money = balance * params.risk_percent / 100.0
    return normalize_lots(risk_money / loss_per_lot, params)
