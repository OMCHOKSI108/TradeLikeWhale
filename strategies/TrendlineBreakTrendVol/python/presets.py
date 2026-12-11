"""Named parameter sets: the faithful EA port and the measured adaptations.

Each preset is a small dict of overrides on :class:`TrendlineParams`, so the
defaults stay the literal EA values and every deviation is explicit.

Evidence for the two adaptations comes from the same MT5 XAUUSD M15 sample
(2022-05 -> 2026-12) and is summarised in ``docs/TRENDLINE_BACKTEST.md``.
The short version:

* ``ea_default``: 850 trades, -23.7R, t = -0.58. The EA as shipped has no
  measurable edge on this sample.
* ``trend_vol``: the higher-timeframe EMA filter, a 4R target and a volatility
  floor turn that into +117.2R over 849 trades (t = 2.43, +182%). The R surface
  is smooth in both levers, not a single lucky cell, and the untouched 2022
  slice is slightly positive rather than negative.
* ``swing``: highest R per trade (+0.24R, t = 3.4, max DD -9%) but it holds
  positions for weeks; one trade ran 200 days. It is a different product, not
  an intraday breakout.

None of this is a profitability claim. These are in-sample results on one
broker feed; the only untouched window (2022) is roughly flat.
"""

from dataclasses import replace

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.specs import spec_for

# Cost model for the $200 / 50x live-account study. XAUUSD is an ECN gold CFD
# with $7 per standard lot round-turn; BTCUSD is a 0.05% round-turn CFD on a
# bid-only feed, so it also carries fractional slippage.
LIVE_COSTS: dict[str, dict] = {
    "XAUUSD": {
        "commission_per_lot_round_turn": 7.0,
        "commission_pct": 0.0,
        "slippage_points": 2.0,
        "slippage_pct": 0.0,
    },
    "BTCUSD": {
        "commission_per_lot_round_turn": 0.0,
        "commission_pct": 0.0005,
        "slippage_points": 0.0,
        "slippage_pct": 0.0002,
    },
}

PRESETS: dict[str, dict] = {
    # Literal port of the .mq5 defaults. Do not "improve" this one.
    "ea_default": {},
    # Trend filter + volatility floor + wide target. Same entries, better exits.
    # RR 5.0 is the measured best return (M15); the volatility floor stays at
    # the 0.12% plateau. See docs/TRENDLINE_BACKTEST.md for the grid.
    "trend_vol": {
        "trend_filter": "htf_ema",
        "rr": 5.0,
        "min_atr_pct": 0.12,
        # No new entries Sat/Sun; open trades are held to SL/TP.
        "no_trade_weekdays": (5, 6),
    },
    # Lower-risk sibling of trend_vol: M30, RR 3.5, best PF/drawdown balance.
    "trend_vol_balanced": {
        "trend_filter": "htf_ema",
        "rr": 3.5,
        "min_atr_pct": 0.12,
        "no_trade_weekdays": (5, 6),
    },
    # Raw LuxAlgo breaks, no trend/volatility filter (both are the dataclass
    # defaults), executed by this engine. Its own best fit is M30 with RR 3.5.
    "raw_pine": {
        "trend_filter": "off",
        "rr": 3.5,
        "no_trade_weekdays": (5, 6),
    },
    # Structural stop variant: low frequency, long holds, small drawdown.
    "swing": {
        "trend_filter": "htf_ema",
        "sl_mode": "swing",
    },
    # Monthly-consistency preset for small live accounts. Combines the HTF EMA
    # trend with an ADX chop filter and a breakout-bar confirmation, then takes
    # profit at a lower RR with breakeven protection. Execution is the live
    # broker model: lot step, min-lot guardrail, 50x margin, shared risk cap and
    # a 6% / 5-day circuit breaker. The grid in docs/TRENDLINE_BACKTEST.md
    # selects RR and management; these are the defaults.
    # Defaults intentionally left at the dataclass values: htf_minutes=240,
    # htf_ema_period=50, use_breakeven=True, breakeven_r=1.0,
    # min_lot_risk_cap_pct=3.0, margin_level_min=150, portfolio_risk_cap_pct=3.0,
    # drawdown_window_days=5.
    # REJECTED and deliberately NOT exposed in the API/frontend dropdown.
    #
    # The brief's monthly-consistency gate (ADX(14) > 20 + breakout range/volume
    # confirmation, 1.2-2.5R, breakeven at +1R) was swept over M15/M30 x RR x
    # management and validated on 2025-01..2026-12. It loses on both symbols:
    #   XAUUSD M15 chop+range, RR5, +real costs : -7.3% (189 trades)
    #   BTCUSD M15 chop+range, RR5, +real costs : -53.1% (242 trades)
    # Removing the ADX/range gate and moving to H1 flips both positive. See
    # docs/TRENDLINE_BACKTEST.md, "Monthly-consistency study". Kept only so the
    # rejected configuration stays reproducible.
    "trend_vol_monthly": {
        "trend_filter": "htf_ema",
        "chop_filter": True,
        "adx_min": 20.0,
        "min_range_atr": 1.0,
        "volume_mult": 1.1,
        "rr": 1.5,
        "use_trailing": False,
        "no_trade_weekdays": (5, 6),
        "exact_lot_sizing": True,
        "risk_percent": 1.5,
        "leverage": 50.0,
        "initial_balance": 200.0,
        "drawdown_pause_pct": 0.06,
    },
}


def build(name: str = "ea_default", **overrides) -> TrendlineParams:
    """Return validated params for ``name`` with ``overrides`` applied last."""
    if name not in PRESETS:
        raise ValueError(f"unknown preset {name!r}; choose from {sorted(PRESETS)}")
    changes = {**PRESETS[name], **overrides}
    return replace(TrendlineParams(), **changes)


def build_monthly(symbol: str, **overrides) -> TrendlineParams:
    """Build ``trend_vol_monthly`` with the symbol's contract and live costs.

    Leverage is pinned to 50x for both symbols, per the $200 account brief,
    instead of the research specs (100x gold / 10x crypto).
    """
    spec = spec_for(symbol)
    costs = LIVE_COSTS.get(symbol.rstrip("#"))
    if costs is None:
        raise ValueError(f"no live cost model for {symbol!r}")
    changes = {
        **PRESETS["trend_vol_monthly"],
        "symbol": symbol.rstrip("#"),
        "contract_size": spec["contract_size"],
        "point": spec["point"],
        "lot_min": spec["lot_min"],
        "lot_step": spec["lot_step"],
        "lot_max": spec["lot_max"],
        "leverage": 50.0,
        **costs,
        **overrides,
    }
    return replace(TrendlineParams(), **changes)
