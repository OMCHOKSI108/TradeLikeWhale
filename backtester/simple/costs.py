"""Cost regimes for the simple backtester.

The numbers come from ``backtester/costs.yaml`` through ``fee_regimes`` so the
simple path and the existing engine can never disagree about a fee. Delta's
spread/slippage assumptions are separate from its percentage maker/taker fee
and GST fields.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any

from backtester.costs import load_cost_profile
from backtester.fee_regimes import FEE_REGIMES, FeeRegime


@dataclass(frozen=True, slots=True)
class FeeQuote:
    base: float
    gst: float
    total: float


@dataclass(frozen=True, slots=True)
class CostProfile:
    key: str
    label: str
    profile: str
    spread_bps: float
    slippage_bps: float
    commission_per_lot: float
    funding_per_lot_per_day: float
    maker_fee_rate: float = 0.0
    taker_fee_rate: float = 0.0
    gst_rate: float = 0.0

    @classmethod
    def load(cls, regime: FeeRegime) -> CostProfile:
        values = load_cost_profile(regime.profile)
        return cls(
            key=regime.key,
            label=regime.label,
            profile=regime.profile,
            spread_bps=values["spread_bps"],
            slippage_bps=values["slippage_bps"],
            commission_per_lot=values["commission_per_lot"],
            funding_per_lot_per_day=values["funding_per_lot_per_day"],
            maker_fee_rate=values.get("maker_fee_rate", 0.0),
            taker_fee_rate=values.get("taker_fee_rate", 0.0),
            gst_rate=values.get("gst_rate", 0.0),
        )

    def half_spread(self, price: float) -> float:
        return price * self.spread_bps / 20000.0

    def slippage(self, price: float) -> float:
        return price * self.slippage_bps / 10000.0

    def fill_price(self, side: str, raw_price: float, *, entering: bool) -> float:
        """Cross the spread/slippage adversely on both entry and exit."""
        buying = (side == "BUY") == entering
        adverse = self.half_spread(raw_price) + self.slippage(raw_price)
        return raw_price + adverse if buying else raw_price - adverse

    def spread_cost(self, price: float, volume: float, contract: float) -> float:
        return self.half_spread(price) * volume * contract

    def slippage_cost(self, price: float, volume: float, contract: float) -> float:
        return self.slippage(price) * volume * contract

    def commission(self, volume: float) -> float:
        return self.commission_per_lot * volume

    def trade_fee(
        self,
        price: float,
        volume: float,
        contract: float,
        *,
        liquidity: str = "taker",
        account_factor: float = 1.0,
    ) -> FeeQuote:
        """Quote broker trading fees on order notional, including GST."""
        if liquidity not in {"maker", "taker"}:
            raise ValueError("liquidity must be maker or taker")
        rate = self.maker_fee_rate if liquidity == "maker" else self.taker_fee_rate
        notional = price * volume * contract * account_factor
        base = notional * rate if rate else self.commission(volume)
        gst = base * self.gst_rate
        return FeeQuote(base=base, gst=gst, total=base + gst)

    def funding(self, volume: float, days: int) -> float:
        return self.funding_per_lot_per_day * volume * max(0, days)

    def for_contract(self, contract: Any) -> CostProfile:
        """Apply verified product fee fields without changing MT5 profiles."""
        if self.profile != "delta":
            return self
        return replace(
            self,
            maker_fee_rate=contract.maker_fee_rate or self.maker_fee_rate,
            taker_fee_rate=contract.taker_fee_rate or self.taker_fee_rate,
            gst_rate=contract.gst_rate or self.gst_rate,
        )

    def meta(self) -> dict[str, Any]:
        return asdict(self)


def regimes() -> tuple[CostProfile, ...]:
    """The two required result blocks: MT5/ECN and Delta Exchange."""
    return tuple(CostProfile.load(regime) for regime in FEE_REGIMES)


def zero_costs() -> CostProfile:
    """Explicit zero-cost profile used by unit tests; never a production default."""
    return CostProfile("zero", "Zero costs", "zero", 0.0, 0.0, 0.0, 0.0)


__all__ = ["CostProfile", "FeeQuote", "regimes", "zero_costs"]
