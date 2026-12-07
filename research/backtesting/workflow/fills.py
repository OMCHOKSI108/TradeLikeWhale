"""Spread, slippage, commission, and mark-to-market pricing."""

from research.backtesting.workflow.config import BacktestConfig
from research.backtesting.workflow.models import Position
from research.backtesting.workflow.specs import SymbolSpec


class CostModel:
    def __init__(self, config: BacktestConfig, spec: SymbolSpec) -> None:
        self.config = config
        self.spec = spec

    def half_spread(self, price: float) -> float:
        if self.config.costs.spread is not None:
            return self.config.costs.spread / 2
        bps = self.config.costs.spread_bps
        if bps is None:
            bps = self.spec.spread_bps
        return price * bps / 20000

    def slippage(self, price: float) -> float:
        return price * self.config.costs.slippage_bps / 10000

    def commission(self, volume: float) -> float:
        rate = self.config.costs.commission_per_lot
        if rate is None:
            rate = self.spec.commission_per_lot
        return rate * volume

    def fill_price(self, side: str, raw_price: float, *, entering: bool) -> float:
        buying = (side == "BUY") == entering
        adverse = self.half_spread(raw_price) + self.slippage(raw_price)
        return raw_price + adverse if buying else raw_price - adverse

    def spread_cost(self, price: float, volume: float, contract_size: float) -> float:
        return self.half_spread(price) * volume * contract_size

    def slippage_cost(self, price: float, volume: float, contract_size: float) -> float:
        return self.slippage(price) * volume * contract_size

    def unrealized(self, positions: list[Position], close: float) -> float:
        total = 0.0
        for position in positions:
            if position.side == "BUY":
                price = close - self.half_spread(close)
                total += (price - position.entry_price) * position.volume * position.contract_size
            else:
                price = close + self.half_spread(close)
                total += (position.entry_price - price) * position.volume * position.contract_size
        return total
