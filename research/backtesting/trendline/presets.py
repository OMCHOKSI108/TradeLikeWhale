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

from research.backtesting.trendline.params import TrendlineParams

PRESETS: dict[str, dict] = {
    # Literal port of the .mq5 defaults. Do not "improve" this one.
    "ea_default": {},
    # Trend filter + volatility floor + wide target. Same entries, better exits.
    "trend_vol": {
        "trend_filter": "htf_ema",
        "rr": 4.0,
        "min_atr_pct": 0.12,
    },
    # Structural stop variant: low frequency, long holds, small drawdown.
    "swing": {
        "trend_filter": "htf_ema",
        "sl_mode": "swing",
    },
}


def build(name: str = "ea_default", **overrides) -> TrendlineParams:
    """Return validated params for ``name`` with ``overrides`` applied last."""
    if name not in PRESETS:
        raise ValueError(f"unknown preset {name!r}; choose from {sorted(PRESETS)}")
    changes = {**PRESETS[name], **overrides}
    return replace(TrendlineParams(), **changes)
