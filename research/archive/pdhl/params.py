"""Parameters for the BoomingBulls PDHL strategy.

PDHL = Previous Day High / Previous Day Low. The setup is a liquidity sweep of
the prior session's extreme, confirmed by the EMA turning in the reversal
direction, entered with a fixed 1:3 risk/reward and a stop that always trails at
50% of the profit already made.

The frozen dataclass inherits the simulation plumbing (contract spec, sizing,
costs, balance) from ``TrendlineParams`` so PnL accounting is identical across
strategies. The inherited trendline-only fields (length, sl_mode, trend_filter,
breakeven, ATR trailing...) are **not read** by this engine; only the fields
listed below matter.
"""

from dataclasses import dataclass, replace
from typing import cast

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


@dataclass(frozen=True, slots=True)
class PdhParams(TrendlineParams):
    # --- PDHL specific -----------------------------------------------------
    # "Past day" = the previous broker-server day that has bars in the feed.
    pdh_lookback_days: int = 1
    # Bars allowed between the sweep and the EMA confirmation, else the setup
    # is dropped.
    confirm_bars: int = 6
    # Stop sits just beyond the sweep extreme, padded by this fraction of ATR.
    sweep_buffer_atr: float = 0.10
    # "Trail SL at 50%": once price is trail_trigger_r in profit, keep the stop
    # at 50% of the best profit reached (locks half, ratchets only forward).
    trail_lock: float = 0.5
    trail_trigger_r: float = 0.5
    # --- overrides of the inherited defaults -------------------------------
    rr: float = 3.0
    ema_slope_bars: int = 3

    def __post_init__(self) -> None:
        # Explicit base call: zero-argument ``super()`` breaks under
        # ``slots=True`` on Python 3.12 (the decorator recreates the class).
        TrendlineParams.__post_init__(self)
        if self.pdh_lookback_days != 1:
            raise ValueError("only the immediately previous session is supported (PDHL)")
        if self.confirm_bars < 1:
            raise ValueError("confirm_bars must be >= 1")
        if self.sweep_buffer_atr < 0:
            raise ValueError("sweep_buffer_atr cannot be negative")
        if not 0 < self.trail_lock <= 1:
            raise ValueError("trail_lock must be in (0, 1]")
        if self.trail_trigger_r <= 0:
            raise ValueError("trail_trigger_r must be positive")
        if self.rr <= 1:
            raise ValueError("rr must be > 1 for a 1:R target")
        if self.ema_period < 2 or self.ema_slope_bars < 1:
            raise ValueError("ema_period/ema_slope_bars must be positive")


# Payload keys the API/worker are allowed to override. Anything else is ignored
# rather than silently accepted, so a typo cannot change the tested rules.
OVERRIDES = {
    "initial_balance",
    "risk_percent",
    "use_risk",
    "fixed_lot",
    "commission_per_lot",
    "slippage_points",
    "ema_period",
    "ema_slope_bars",
    "confirm_bars",
    "sweep_buffer_atr",
    "trail_lock",
    "trail_trigger_r",
    "rr",
    # reused from the inherited plumbing: ATR length for the sweep buffer
    "sl_atr_period",
}


def build(**overrides) -> PdhParams:
    """Build the spec from the defaults, rejecting unknown override keys."""
    unknown = sorted(set(overrides) - OVERRIDES)
    if unknown:
        raise ValueError(f"unknown PDHL parameter(s): {', '.join(unknown)}")
    clean = {key: value for key, value in overrides.items() if value is not None}
    return replace(PdhParams(), **clean)


def with_contract(params: PdhParams, symbol: str, spec: dict) -> PdhParams:
    """Apply a symbol's verified contract spec, keeping the strategy rules.

    ``dataclasses.replace`` cannot see the inherited fields through mypy, so the
    base class is used for the call and the result cast back.
    """
    base = cast(TrendlineParams, params)
    updated = replace(
        base,
        symbol=symbol.rstrip("#"),
        contract_size=spec["contract_size"],
        point=spec["point"],
        lot_min=spec["lot_min"],
        lot_step=spec["lot_step"],
        lot_max=spec["lot_max"],
        leverage=spec["leverage"],
    )
    return cast(PdhParams, updated)
