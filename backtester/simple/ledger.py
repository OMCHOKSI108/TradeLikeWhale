"""Position accounting for the simple engine.

Cash flow is explicit: entry commission leaves the balance at entry, the exit
releases fill-price PnL minus exit commission and accrued funding.  The trade
record still reports the raw price move and every cost separately.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from backtester.simple.costs import CostProfile
from backtester.simple.models import Contract, EngineSettings
from backtester.simple.trades import SimpleTrade


@dataclass(slots=True)
class OpenPosition:
    side: str
    quantity: float
    entry_raw: float
    entry_fill: float
    entry_time: str
    entry_bar: int
    sl: float
    tp: float
    risk: float
    entry_commission: float
    entry_gst: float
    entry_spread: float
    entry_slippage: float
    stop_reason: str = "SL"
    funding: float = 0.0
    funding_last: str = ""


def stamp(value: object) -> str:
    """Return a stable UTC ISO timestamp for CSV and state."""
    current = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat()


def completed_days(previous: str, current: str) -> int:
    before = datetime.fromisoformat(previous.replace("Z", "+00:00"))
    after = datetime.fromisoformat(current.replace("Z", "+00:00"))
    if before.tzinfo is None:
        before = before.replace(tzinfo=UTC)
    if after.tzinfo is None:
        after = after.replace(tzinfo=UTC)
    return max(0, int((after - before).total_seconds() // 86400))


def usd_factor(contract: Contract, price: float) -> float:
    """Account-currency (USD) per quote-currency unit at ``price``.

    JPY-quoted pairs price profit, spread and margin in yen, so they are
    converted at the current rate the same way the paper broker does.
    """
    if contract.quote_is_jpy and price:
        return 1.0 / price
    return 1.0


def unrealized(position: OpenPosition, mark: float, contract: Contract) -> float:
    direction = 1.0 if position.side == "BUY" else -1.0
    gross = (mark - position.entry_fill) * direction * position.quantity * contract.size
    return gross * usd_factor(contract, mark)


def close_position(
    position: OpenPosition,
    *,
    raw_exit: float,
    time: str,
    bar: int,
    reason: str,
    costs: CostProfile,
    settings: EngineSettings,
    trade_number: int,
) -> tuple[SimpleTrade, float]:
    """Close one position and return its trade record plus realized cash."""
    contract = settings.contract
    direction = 1.0 if position.side == "BUY" else -1.0
    exit_fill = costs.fill_price(position.side, raw_exit, entering=False)
    factor = usd_factor(contract, exit_fill)
    exit_fee = costs.trade_fee(
        raw_exit,
        position.quantity,
        contract.size,
        account_factor=factor,
    )
    exit_commission = exit_fee.base
    exit_spread = costs.spread_cost(raw_exit, position.quantity, contract.size) * factor
    exit_slippage = costs.slippage_cost(raw_exit, position.quantity, contract.size) * factor
    gross_raw = (
        (raw_exit - position.entry_raw) * direction * position.quantity * contract.size * factor
    )
    gross_fill = (
        (exit_fill - position.entry_fill) * direction * position.quantity * contract.size * factor
    )
    total_costs = (
        position.entry_spread
        + position.entry_slippage
        + exit_spread
        + exit_slippage
        + position.entry_commission
        + exit_commission
        + position.entry_gst
        + exit_fee.gst
        + position.funding
    )
    points = (
        (exit_fill - position.entry_fill) * direction / contract.point if contract.point else 0.0
    )
    trade = SimpleTrade(
        trade_id=f"T{trade_number:06d}",
        strategy_id=settings.strategy_id,
        symbol=settings.symbol,
        timeframe=settings.timeframe,
        regime=settings.regime,
        side=position.side,
        entry_time=position.entry_time,
        entry_price=position.entry_raw,
        entry_fill_price=position.entry_fill,
        exit_time=time,
        exit_price=raw_exit,
        exit_fill_price=exit_fill,
        quantity=position.quantity,
        gross_pnl=gross_raw,
        spread_cost=position.entry_spread + exit_spread,
        slippage_cost=position.entry_slippage + exit_slippage,
        commission=position.entry_commission + exit_commission,
        funding=position.funding,
        costs=total_costs,
        net_pnl=gross_raw - total_costs,
        exit_reason=reason,
        bars_held=max(0, bar - position.entry_bar),
        points=points,
        gst=position.entry_gst + exit_fee.gst,
    )
    realized_cash = gross_fill - exit_commission - exit_fee.gst - position.funding
    return trade, realized_cash


__all__ = [
    "OpenPosition",
    "close_position",
    "completed_days",
    "stamp",
    "unrealized",
    "usd_factor",
]
