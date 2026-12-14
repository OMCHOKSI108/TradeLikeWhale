"""Trade records and the mandatory per-run trades CSV."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

TRADE_COLUMNS = (
    "trade_id",
    "strategy_id",
    "symbol",
    "timeframe",
    "regime",
    "side",
    "entry_time",
    "entry_price",
    "entry_fill_price",
    "exit_time",
    "exit_price",
    "exit_fill_price",
    "quantity",
    "gross_pnl",
    "spread_cost",
    "slippage_cost",
    "commission",
    "funding",
    "costs",
    "net_pnl",
    "exit_reason",
    "bars_held",
    "points",
    "gst",
)


@dataclass(slots=True)
class SimpleTrade:
    """One completed round trip in one fee regime.

    ``entry_price``/``exit_price`` are raw market prices.  ``gross_pnl`` is the
    raw price move; ``costs`` is the explicit sum of spread, slippage,
    commission and funding; ``net_pnl = gross_pnl - costs``.  The fill prices
    are kept beside them so the arithmetic can be audited without re-running.

    ``points`` is the signed executed price move in the contract's points, so
    trades on different symbols can be compared and totalled without mixing lot
    sizes. It is computed from the fill prices, so it reflects spread and
    slippage paid to execute the trade while remaining independent of lot size
    and cash fees. It is not a per-regime constant: different costs move the
    fills, which triggers stops and targets at different bars, so the MT5 and
    Delta runs can hold different trades.
    """

    trade_id: str
    strategy_id: str
    symbol: str
    timeframe: str
    regime: str
    side: str
    entry_time: str
    entry_price: float
    entry_fill_price: float
    exit_time: str
    exit_price: float
    exit_fill_price: float
    quantity: float
    gross_pnl: float
    spread_cost: float
    slippage_cost: float
    commission: float
    funding: float
    costs: float
    net_pnl: float
    exit_reason: str
    bars_held: int
    points: float
    gst: float = 0.0

    @property
    def pnl(self) -> float:
        """Alias expected by ``backtester.metrics.compute_metrics``."""
        return self.net_pnl

    @property
    def funding_cost(self) -> float:
        """Alias expected by ``backtester.metrics.compute_metrics``."""
        return self.funding


def write_trades(trades: list[SimpleTrade], path: Path) -> None:
    """Write a deterministic CSV, header included even when there are no trades."""
    rows = [asdict(trade) for trade in trades]
    frame = pd.DataFrame(rows, columns=list(TRADE_COLUMNS))
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False, float_format="%.10f", lineterminator="\n")
    temporary.replace(path)


__all__ = ["SimpleTrade", "TRADE_COLUMNS", "write_trades"]
