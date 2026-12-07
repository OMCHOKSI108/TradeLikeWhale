"""Records produced by the trendline breakout simulation."""

from dataclasses import dataclass, field

from research.backtesting.trendline.params import TrendlineParams


@dataclass(slots=True)
class OpenPosition:
    side: str
    entry_time: str
    entry_price: float
    volume: float
    sl: float
    tp: float
    atr: float
    entry_bar: int
    initial_risk: float
    sl_initial: float
    risk_money: float


@dataclass(slots=True)
class Trade:
    side: str
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    volume: float
    sl_initial: float
    tp: float
    exit_reason: str
    bars_held: int
    gross_pnl: float
    commission: float
    net_pnl: float
    r_multiple: float
    balance_after: float


@dataclass(slots=True)
class BacktestResult:
    params: TrendlineParams
    trades: list[Trade]
    equity_curve: list[dict]
    skipped: list[dict] = field(default_factory=list)
    signals: dict[str, int] = field(default_factory=dict)
    data_start: str = ""
    data_end: str = ""
    rows: int = 0
