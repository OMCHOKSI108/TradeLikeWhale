"""Records produced by the trendline breakout simulation."""

from dataclasses import dataclass, field

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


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
    # Live-account bookkeeping. Defaults keep the legacy single-symbol path and
    # its tests working without touching every construction site.
    symbol: str = ""
    margin: float = 0.0
    initial_volume: float = 0.0
    partial_done: bool = False
    entry_cost: float = 0.0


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
    symbol: str = ""
    partial: bool = False
    # Signed executed price movement in instrument points. This is independent
    # of lot size and cash P&L, and uses the same semantics as the simple
    # backtester: profitable BUY/SELL movement is positive.
    points: float = 0.0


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


@dataclass(slots=True)
class PortfolioResult:
    """Shared-equity run across several symbols."""

    params: dict[str, TrendlineParams]
    trades: list[Trade]
    equity_curve: list[dict]
    skipped: list[dict] = field(default_factory=list)
    signals: dict[str, dict] = field(default_factory=dict)
    data_start: str = ""
    data_end: str = ""
    rows: int = 0
    mode: str = "compound"
    reset_balance: float = 0.0
    # Cumulative cash withdrawn (or topped up) by the monthly reset.
    cash_flow: float = 0.0
    monthly: list[dict] = field(default_factory=list)
