"""Deterministic trendline-breakout backtest (simulation only).

Derived from TrendlineBreakEA.mq5, itself a port of "Trendlines with Breaks
[LuxAlgo]" (c) LuxAlgo, CC BY-NC-SA 4.0. Non-commercial research use only.
"""

from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.simulate import run
from research.backtesting.trendline.stats import summarize

__all__ = ["TrendlineParams", "run", "summarize"]
