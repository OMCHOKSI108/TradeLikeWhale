"""Exact broker economics for a small live account.

The simulator used to size with fractional lots (``risk_money / loss_per_lot``)
and never asked whether the broker could even accept the order. That is fine
for a $10k research account and wrong for a $200 account with a 0.01 lot floor.

This module is deliberately dependency-free: the API and the research grid both
import it, and every number here is a pure function of the params dataclass.

Conventions
-----------
* ``entry`` is the actual fill price (ask for a buy, bid for a sell).
* ``sl`` is the stop *price level*. For a buy the stop is filled at the bid, so
  the price distance already carries one spread crossing; we do not add the
  spread to the risk a second time.
* Commission is charged round-turn. ``commission_per_lot`` keeps its historical
  per-side meaning (``x2``), and ``commission_per_lot_round_turn`` is the
  explicit MT5 ECN figure. ``commission_pct`` is a fraction of notional, used by
  the crypto feed.
"""

import math
from dataclasses import dataclass

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams

_EPS = 1e-9


@dataclass(frozen=True, slots=True)
class Sizing:
    """One sizing decision: volume, true risk in account currency, and why."""

    volume: float
    risk_money: float
    cost_per_lot: float
    reason: str | None = None

    @property
    def ok(self) -> bool:
        return self.reason is None and self.volume > 0


def round_turn_commission_per_lot(params: TrendlineParams, price: float) -> float:
    """Commission for one full lot, both sides included."""
    fixed = params.commission_per_lot * 2.0 + params.commission_per_lot_round_turn
    pct = params.commission_pct * price * params.contract_size
    return fixed + pct


def cost_per_lot(entry: float, sl: float, params: TrendlineParams) -> float:
    """Worst-case loss for one lot if the stop fills at ``sl``.

    Includes the round-turn commission. The spread is already embedded in the
    ask-entry / bid-exit pair, so it is not added again.
    """
    distance = abs(entry - sl)
    return distance * params.contract_size + round_turn_commission_per_lot(params, entry)


def max_loss_cost_per_lot(entry: float, sl: float, params: TrendlineParams) -> float:
    """Conservative initial-stop loss for one lot, including modeled slippage."""
    slippage = adverse_slippage(entry, params) + adverse_slippage(sl, params)
    return cost_per_lot(entry, sl, params) + slippage * params.contract_size


def normalize_lots(lots: float, params: TrendlineParams) -> float:
    """Floor to the broker lot step, then clamp to the min/max band."""
    step = params.lot_step
    if step <= 0:
        return 0.0
    # +eps so 0.02/0.01 stays 2 lots after float division.
    steps = math.floor(lots / step + _EPS)
    lots = steps * step
    if lots < params.lot_min:
        return 0.0
    return round(min(lots, params.lot_max), 8)


def size_lot(
    entry: float,
    sl: float,
    equity: float,
    params: TrendlineParams,
) -> Sizing:
    """Size the smallest volume that fits the risk budget, or reject it.

    With ``exact_lot_sizing`` the decision follows the live-account rule: floor
    to ``lot_step``; if that is below ``lot_min`` only take the min lot when its
    true risk is inside ``min_lot_risk_cap_pct`` of equity. Otherwise the trade
    is skipped instead of silently over-risking a tiny account.
    """
    if entry <= 0 or sl <= 0 or entry == sl:
        return Sizing(0.0, 0.0, 0.0, "invalid stop")
    cost = (
        max_loss_cost_per_lot(entry, sl, params)
        if params.max_loss_per_trade > 0
        else cost_per_lot(entry, sl, params)
    )
    if cost <= 0 or equity <= 0:
        return Sizing(0.0, 0.0, cost, "invalid risk")

    if params.max_loss_per_trade > 0:
        budget = params.max_loss_per_trade
        raw = budget / cost
        if raw < params.lot_min:
            return Sizing(0.0, cost, cost, "max_loss_per_trade")
        lots = normalize_lots(raw, params)
        return Sizing(lots, cost * lots, cost) if lots > 0 else Sizing(0.0, cost, cost)

    if not params.use_risk:
        lots = normalize_lots(params.fixed_lot, params)
        if lots <= 0:
            return Sizing(0.0, 0.0, cost, "fixed lot below minimum")
        return Sizing(lots, cost * lots, cost)

    budget = equity * params.risk_percent / 100.0
    raw = budget / cost
    lots = normalize_lots(raw, params)
    if lots > 0:
        return Sizing(lots, cost * lots, cost)

    # Below the broker minimum: the only order it will accept risks
    # cost * lot_min. On a small account that is often more than the target.
    min_risk = cost * params.lot_min
    cap = equity * params.min_lot_risk_cap_pct / 100.0
    if params.exact_lot_sizing and min_risk > cap + _EPS:
        return Sizing(0.0, min_risk, cost, "min_lot_risk")
    return Sizing(params.lot_min, min_risk, cost)


def required_margin(entry: float, volume: float, params: TrendlineParams) -> float:
    """Broker margin for one new position at the account leverage."""
    if params.leverage <= 0:
        return float("inf")
    return entry * params.contract_size * volume / params.leverage


def margin_level(equity: float, used_margin: float) -> float:
    """MT5 margin level in percent; infinite when nothing is used."""
    if used_margin <= 0:
        return math.inf
    return 100.0 * equity / used_margin


def margin_allows(
    equity: float,
    used_margin: float,
    new_margin: float,
    params: TrendlineParams,
) -> bool:
    """Reject an entry that would push the margin level below the floor."""
    after = used_margin + new_margin
    if after <= 0:
        return True
    return margin_level(equity, after) >= params.margin_level_min - _EPS


def portfolio_risk_allows(
    equity: float,
    open_risk: float,
    new_risk: float,
    params: TrendlineParams,
) -> bool:
    """Cap simultaneous risk across every symbol on the shared account."""
    if not params.exact_lot_sizing:
        return True
    budget = equity * params.portfolio_risk_cap_pct / 100.0
    return open_risk + new_risk <= budget + _EPS


def adverse_slippage(price: float, params: TrendlineParams) -> float:
    """Per-side adverse slippage in price units (points plus fractional)."""
    return params.slippage_points * params.point + params.slippage_pct * price


__all__ = [
    "Sizing",
    "cost_per_lot",
    "max_loss_cost_per_lot",
    "margin_allows",
    "margin_level",
    "normalize_lots",
    "portfolio_risk_allows",
    "required_margin",
    "round_turn_commission_per_lot",
    "size_lot",
    "adverse_slippage",
]
