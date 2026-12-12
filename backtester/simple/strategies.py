"""Strategy adapters that expose the *real* decision code to the simple engine.

Only the per-bar decisions are shared.  Execution (fills, costs, stops) lives in
the simple engine so it can be audited without the live worker's broker state.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from backtester.simple.decision import Decision, from_runtime
from strategies.TrendlineBreakTrendVol.python.signals import prepare
from strategies.TrendlineBreakTrendVol.python.strategy_v1 import TrendlineStrategy

# ``decide_prepared`` refuses frames shorter than this.  The live worker fetches
# ~1000 bars, so a backtest that starts trading before 200 bars would be more
# eager than live.  Enforce the same minimum history explicitly.
MIN_HISTORY = 200


class TrendlineDecider:
    """Thin adapter over ``TrendlineStrategy`` (the class the worker builds)."""

    strategy_id = "TrendlineBreakTrendVol"

    def __init__(self, parameters: dict[str, Any]) -> None:
        self.runtime = TrendlineStrategy(parameters)
        self.params = self.runtime.params

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Compute every causal series once; the engine only reads rows."""
        prepared = prepare(frame.copy(), self.params)
        prepared["ts"] = pd.to_datetime(prepared["ts"], utc=True)
        return prepared.sort_values("ts", kind="mergesort").reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        """Evaluate closed bar ``index``; never look past it."""
        if index < 0 or index >= len(prepared):
            raise IndexError(f"bar {index} outside prepared frame of {len(prepared)}")
        if index + 1 < MIN_HISTORY:
            return Decision("HOLD")
        return from_runtime(self.runtime.decide_prepared(prepared, index))

    def live(self, frame: pd.DataFrame) -> Decision:
        """The exact call the worker makes; ``frame`` ends with the forming bar."""
        return from_runtime(self.runtime.decide(frame))


def build_decider(strategy_id: str, parameters: dict[str, Any]) -> TrendlineDecider:
    if strategy_id != TrendlineDecider.strategy_id:
        raise ValueError(
            f"Simple backtests currently support {TrendlineDecider.strategy_id} only; "
            f"add an adapter for {strategy_id!r} in backtester/simple/strategies.py"
        )
    return TrendlineDecider(parameters)


__all__ = ["MIN_HISTORY", "TrendlineDecider", "build_decider"]
