"""Validated parameters mirroring the TrendlineBreakEA inputs."""

import math
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class TrendlineParams:
    # Trendline (LuxAlgo port)
    length: int = 14
    slope_mult: float = 1.0
    slope_method: str = "atr"  # atr | stdev | linreg

    # Stops / targets
    sl_mode: str = "atr"  # atr | swing | candle
    sl_atr_period: int = 14
    sl_atr_mult: float = 1.5
    sl_buffer_points: float = 0.0
    rr: float = 2.5
    max_risk_atr: float = 0.0

    # Entry quality
    confirm_atr: float = 0.0  # require close to clear the line by k*ATR
    min_atr_pct: float = 0.0  # skip bars whose ATR/close is below this percent

    # Trend filter
    trend_filter: str = "adx_ema"  # off | adx | ema | adx_ema | htf_ema
    adx_period: int = 14
    adx_min: float = 22.0
    adx_direction: bool = True
    ema_period: int = 50
    ema_slope_bars: int = 5
    htf_minutes: int = 240
    htf_ema_period: int = 50

    # Breakeven / trailing
    use_breakeven: bool = True
    breakeven_r: float = 1.0
    breakeven_points: float = 0.0
    use_trailing: bool = True
    trail_start_r: float = 1.5
    trail_atr_period: int = 14
    trail_atr_mult: float = 1.5
    trail_step_points: float = 10.0

    # Money management
    use_risk: bool = True
    risk_percent: float = 1.0
    fixed_lot: float = 0.10

    # Trade handling
    allow_buy: bool = True
    allow_sell: bool = True
    close_on_opposite: bool = False
    max_spread_points: float = 0.0

    # Simulation-only contract assumptions
    symbol: str = "XAUUSD"
    initial_balance: float = 10000.0
    point: float = 0.01
    contract_size: float = 100.0
    min_stop_points: float = 0.0
    lot_step: float = 0.01
    lot_min: float = 0.01
    lot_max: float = 100.0
    leverage: float = 100.0
    commission_per_lot: float = 0.0
    slippage_points: float = 2.0
    max_margin_usage: float = 1.0
    replay_bars: int = 1500
    seed: int = 42
    output_dir: str = "reports"
    overrides: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.length < 2:
            raise ValueError("length must be >= 2")
        if self.slope_method not in {"atr", "stdev", "linreg"}:
            raise ValueError("slope_method must be atr, stdev or linreg")
        if self.sl_mode not in {"atr", "swing", "candle"}:
            raise ValueError("sl_mode must be atr, swing or candle")
        allowed = {"off", "adx", "ema", "adx_ema", "htf_ema"}
        if self.trend_filter not in allowed:
            raise ValueError(f"trend_filter must be one of {sorted(allowed)}")
        if self.rr <= 0 or self.sl_atr_mult <= 0 or self.sl_atr_period < 1:
            raise ValueError("rr and ATR stop settings must be positive")
        if self.confirm_atr < 0 or self.min_atr_pct < 0:
            raise ValueError("entry-quality filters cannot be negative")
        if not 0 < self.risk_percent <= 100 or not 0 < self.fixed_lot <= self.lot_max:
            raise ValueError("invalid risk or fixed lot")
        if self.point <= 0 or self.contract_size <= 0 or self.leverage <= 0:
            raise ValueError("point, contract_size and leverage must be positive")
        if not 0 < self.lot_min <= self.lot_max or self.lot_step <= 0:
            raise ValueError("invalid lot limits")
        if self.slippage_points < 0 or self.commission_per_lot < 0:
            raise ValueError("costs cannot be negative")
        if self.initial_balance <= 0 or not 0 < self.max_margin_usage <= 1:
            raise ValueError("invalid balance or margin usage")
        if self.replay_bars < 4 * self.length + 20:
            raise ValueError("replay_bars is too small for the swing length")

    @property
    def digits(self) -> int:
        return max(0, int(round(-math.log10(self.point))))

    @property
    def slippage(self) -> float:
        return self.slippage_points * self.point

    @property
    def buffer(self) -> float:
        return self.sl_buffer_points * self.point

    @property
    def breakeven_buffer(self) -> float:
        return self.breakeven_points * self.point

    @property
    def trail_step(self) -> float:
        return self.trail_step_points * self.point
