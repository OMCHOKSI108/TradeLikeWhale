"""Strategy adapters that expose the *real* decision code to the simple engine.

Only the per-bar decisions are backend.shared.  Execution (fills, costs, stops) lives in
the simple engine so it can be audited without the live worker's broker state.

Every registered bundle is supported:

* ``TrendlineBreakTrendVol`` has its own ATR engine and uses ``decide_prepared``.
* The other bundles share the ensemble runtime and are driven through its
  ``prepare``/``signal``/``decide`` surface.

Nothing here re-implements a strategy.  A dedicated adapter is only necessary
when a bundle exposes a decision surface these two adapters cannot describe.
"""

from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Any

import pandas as pd

from backtester.signals import warmup_bars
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
    min_history = MIN_HISTORY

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


def _managed_params(parameters: dict[str, Any]) -> SimpleNamespace | None:
    use_be = bool(parameters.get("use_breakeven", False))
    use_trail = bool(parameters.get("use_trailing", False))
    if not (use_be or use_trail):
        return None
    return SimpleNamespace(
        use_breakeven=use_be,
        use_trailing=use_trail,
        breakeven_r=float(parameters.get("breakeven_r", 1.0)),
        breakeven_points=float(parameters.get("breakeven_points", 0.0)),
        trail_start_r=float(parameters.get("trail_start_r", 1.5)),
        trail_atr_mult=float(parameters.get("trail_atr_mult", 1.5)),
        trail_step_points=float(parameters.get("trail_step_points", 10.0)),
    )


class EnsembleDecider:
    """Adapter over any bundle runtime with ``prepare``/``signal``/``decide``."""

    def __init__(self, strategy_id: str, parameters: dict[str, Any]) -> None:
        from strategies.runtime import build_strategy

        self.strategy_id = strategy_id
        self.parameters = dict(parameters or {})
        self.runtime = build_strategy(strategy_id, self.parameters)
        self.warmup = warmup_bars(self.parameters, strategy_id)
        self.min_history = self.warmup
        self.sl_atr = float(self.parameters.get("sl_atr", 1.5))
        self.tp_atr = float(self.parameters.get("tp_atr", 2.0))
        self.params = _managed_params(self.parameters)

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        """The bundle's own indicator preparation, run exactly once."""
        prepared = self.runtime.prepare(frame.copy())
        prepared["ts"] = pd.to_datetime(prepared["ts"], utc=True)
        return prepared.sort_values("ts", kind="mergesort").reset_index(drop=True)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        """Evaluate closed bar ``index`` using the bundle's ``signal`` method."""
        if index < 0 or index >= len(prepared):
            raise IndexError(f"bar {index} outside prepared frame of {len(prepared)}")
        if index < self.warmup:
            return Decision("HOLD")
        bar = prepared.iloc[index]
        atr = float(bar.get("atr", 0.0) or 0.0)
        if not math.isfinite(atr) or atr <= 0:
            return Decision("HOLD")
        action, _ = self.runtime.signal(bar)
        if action not in {"BUY", "SELL"}:
            # The live runtime returns a bare HOLD payload, so the adapter must
            # not attach an ATR to it; parity compares the whole Decision.
            return Decision("HOLD")
        return Decision(action, atr, self.sl_atr * atr, self.tp_atr * atr)

    def live(self, frame: pd.DataFrame) -> Decision:
        """The exact call the worker makes; ``frame`` ends with the forming bar."""
        return from_runtime(self.runtime.decide(frame))


def build_decider(
    strategy_id: str, parameters: dict[str, Any]
) -> TrendlineDecider | EnsembleDecider:
    """Return the adapter for a registered bundle.

    ``TrendlineBreakTrendVol`` keeps its dedicated adapter.  Every other
    registered bundle shares the ensemble runtime, so ``build_strategy`` is the
    single source of truth for their decision code.
    """
    from strategies.registry import names

    registered = names()
    if strategy_id not in registered:
        raise ValueError(
            f"Unknown strategy {strategy_id!r}; registered bundles: {', '.join(registered)}"
        )
    if strategy_id == TrendlineDecider.strategy_id:
        return TrendlineDecider(parameters)
    return EnsembleDecider(strategy_id, parameters)


__all__ = [
    "MIN_HISTORY",
    "EnsembleDecider",
    "TrendlineDecider",
    "build_decider",
]
