"""Research adapter for the fitted LuxAlgo trendline strategy.

This package is **not** registered with the trading worker: there is no order
path here. The authoritative signal, sizing and execution code is the
simulation engine in ``research/backtesting/trendline``. The adapter only makes
the preset and the run entry point importable from the strategy registry.
"""

from research.backtesting.trendline.presets import build as build_params
from research.backtesting.trendline.simulate import run
from research.backtesting.trendline.stats import summarize

PRESET = "trend_vol"
TIMEFRAME = "15min"
SYMBOL = "XAUUSD"


def params():
    """Return the fitted parameter object (raises on invalid edits)."""
    return build_params(PRESET)


def backtest(frame):
    """Run the simulation on a prepared bid/ask frame and return (result, stats)."""
    result = run(frame, params())
    return result, summarize(result)


__all__ = ["PRESET", "SYMBOL", "TIMEFRAME", "backtest", "params"]
