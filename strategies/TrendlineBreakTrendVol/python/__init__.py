"""Deterministic trendline-breakout backtest (simulation only).

Derived from TrendlineBreakEA.mq5, itself a port of "Trendlines with Breaks
[LuxAlgo]" (c) LuxAlgo, CC BY-NC-SA 4.0. Non-commercial research use only.
"""

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.simulate import run
from strategies.TrendlineBreakTrendVol.python.stats import summarize

__all__ = ["TrendlineParams", "run", "summarize"]
