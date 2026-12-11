"""Deterministic position accounting for historical simulation."""

import math

from research.backtesting.workflow.config import BacktestConfig
from research.backtesting.workflow.fills import CostModel
from research.backtesting.workflow.funding import accrue
from research.backtesting.workflow.models import Position, Trade
from research.backtesting.workflow.specs import SymbolSpec


class Simulator:
    def __init__(self, config: BacktestConfig, spec: SymbolSpec) -> None:
        self.config = config
        self.spec = spec
        self.costs = CostModel(config, spec)
        self.balance = float(config.initial_balance)
        self.positions: list[Position] = []
        self.trades: list[Trade] = []
        self.rejections: list[dict] = []
        self.snapshots: list[dict] = []
        self.seen_requests: set[str] = set()
        self._ticket = 0

    def fill_price(self, side: str, raw_price: float, *, entering: bool) -> float:
        return self.costs.fill_price(side, raw_price, entering=entering)

    def used_margin(self) -> float:
        return sum(position.margin for position in self.positions)

    def unrealized(self, close: float) -> float:
        return self.costs.unrealized(self.positions, close)

    def equity(self, close: float) -> float:
        return self.balance + self.unrealized(close)

    def _reject(self, request_id: str, reason: str, **detail) -> None:
        self.rejections.append({"request_id": request_id, "reason": reason, **detail})

    def _accrue_funding(self, position: Position, time: str) -> float:
        cost = accrue(position, time, self.config.costs.funding_per_lot_per_day)
        self.balance -= cost
        return cost

    def open_position(
        self,
        *,
        request_id: str,
        side: str,
        volume: float,
        raw_price: float,
        sl: float,
        tp: float,
        time: str,
        bar: int,
        equity: float,
    ) -> Position | None:
        if request_id in self.seen_requests:
            self._reject(request_id, "duplicate request")
            return None
        self.seen_requests.add(request_id)
        if side not in {"BUY", "SELL"}:
            self._reject(request_id, "invalid direction")
            return None
        if not all(math.isfinite(value) for value in (volume, raw_price, sl, tp)):
            self._reject(request_id, "non-finite order values")
            return None
        if volume < self.spec.lot_min or volume > self.spec.lot_max:
            self._reject(request_id, "volume outside limits", volume=volume)
            return None
        same = [p for p in self.positions if p.symbol == self.config.symbol]
        if len(same) >= self.config.max_positions_per_symbol:
            self._reject(request_id, "position limit")
            return None
        if len(self.positions) >= self.config.max_positions:
            self._reject(request_id, "portfolio position limit")
            return None
        entry = self.costs.fill_price(side, raw_price, entering=True)
        if side == "BUY" and not (0 < sl < entry < tp):
            self._reject(request_id, "invalid BUY stops")
            return None
        if side == "SELL" and not (tp < entry < sl):
            self._reject(request_id, "invalid SELL stops")
            return None
        margin = volume * self.spec.contract_size * entry * self.spec.margin_rate
        available = max(0.0, equity * self.config.max_margin_usage - self.used_margin())
        if margin > available:
            self._reject(request_id, "insufficient margin", margin=margin)
            return None
        commission = self.costs.commission(volume)
        self._ticket += 1
        position = Position(
            ticket=self._ticket,
            symbol=self.config.symbol,
            side=side,
            volume=volume,
            entry_price=entry,
            entry_time=time,
            entry_bar=bar,
            sl=sl,
            tp=tp,
            contract_size=self.spec.contract_size,
            margin=margin,
            entry_commission=commission,
            entry_spread=self.costs.spread_cost(raw_price, volume, self.spec.contract_size),
            entry_slippage=self.costs.slippage_cost(raw_price, volume, self.spec.contract_size),
            strategy=self.config.strategy or "ensemble",
            funding_last_time=time,
        )
        self.balance -= commission
        self.positions.append(position)
        return position

    def close_position(
        self, position: Position, raw_price: float, time: str, bar: int, reason: str
    ) -> Trade:
        self._accrue_funding(position, time)
        exit_price = self.costs.fill_price(position.side, raw_price, entering=False)
        direction = 1 if position.side == "BUY" else -1
        gross = (
            (exit_price - position.entry_price)
            * direction
            * position.volume
            * position.contract_size
        )
        commission = self.costs.commission(position.volume)
        self.balance += gross - commission
        trade = Trade(
            ticket=position.ticket,
            symbol=position.symbol,
            side=position.side,
            volume=position.volume,
            entry_price=position.entry_price,
            exit_price=exit_price,
            entry_time=position.entry_time,
            exit_time=time,
            entry_bar=position.entry_bar,
            exit_bar=bar,
            sl=position.sl,
            tp=position.tp,
            gross_pnl=gross,
            pnl=gross - position.entry_commission - commission - position.funding_cost,
            commission=position.entry_commission + commission,
            spread_cost=position.entry_spread
            + self.costs.spread_cost(raw_price, position.volume, position.contract_size),
            slippage_cost=position.entry_slippage
            + self.costs.slippage_cost(raw_price, position.volume, position.contract_size),
            funding_cost=position.funding_cost,
            exit_reason=reason,
            strategy=position.strategy,
        )
        self.positions.remove(position)
        self.trades.append(trade)
        return trade

    def apply_bar(self, candle: dict, bar: int) -> list[Trade]:
        closed: list[Trade] = []
        for position in list(self.positions):
            self._accrue_funding(position, candle["ts"])
            open_, high, low = candle["open"], candle["high"], candle["low"]
            hit: tuple[float, str] | None = None
            if position.side == "BUY":
                if open_ <= position.sl:
                    hit = (open_, "SL")
                elif low <= position.sl:
                    hit = (position.sl, "SL")
                elif open_ >= position.tp:
                    hit = (open_, "TP")
                elif high >= position.tp:
                    hit = (position.tp, "TP")
            else:
                if open_ >= position.sl:
                    hit = (open_, "SL")
                elif high >= position.sl:
                    hit = (position.sl, "SL")
                elif open_ <= position.tp:
                    hit = (open_, "TP")
                elif low <= position.tp:
                    hit = (position.tp, "TP")
            if hit:
                closed.append(self.close_position(position, hit[0], candle["ts"], bar, hit[1]))
        return closed

    def snapshot(self, candle: dict, bar: int) -> None:
        close = candle["close"]
        equity = self.equity(close)
        notional = sum(p.volume * p.contract_size * close for p in self.positions)
        self.snapshots.append(
            {
                "time": candle["ts"],
                "bar": bar,
                "balance": round(self.balance, 8),
                "equity": round(equity, 8),
                "open_positions": len(self.positions),
                "exposure": round(notional / equity, 8) if equity > 0 else 0.0,
                "margin_usage": round(self.used_margin() / equity, 8) if equity > 0 else 0.0,
            }
        )
