"""Select the signal engine that matches the active strategy document.

The worker stays broker-agnostic: every adapter turns a DataFrame of candles
into a plain decision dict (action, ATR, stop/target distances). Execution and
risk live elsewhere.
"""

import math

import pandas as pd

from core.strategies.ensemble.implementation import EnsembleStrategy
from core.strategies.trendline.implementation import TrendlineStrategy


class EnsembleLiveStrategy:
    """Adapter for the pre-existing multi-indicator ensemble presets."""

    def __init__(self, parameters: dict) -> None:
        self.parameters = parameters or {}
        self.strategy = EnsembleStrategy(config=self.parameters)

    def decide(self, frame: pd.DataFrame) -> dict:
        if len(frame) < 3:
            return {"action": "HOLD"}
        bar = self.strategy.prepare_data(frame).iloc[-2]
        action, _ = self.strategy.generate_signal(bar)
        atr = float(bar.get("atr", 0))
        if action == "HOLD" or not math.isfinite(atr) or atr <= 0:
            return {"action": "HOLD"}
        sl_distance = float(self.parameters.get("sl_atr", 1.5)) * atr
        tp_distance = float(self.parameters.get("tp_atr", 2.0)) * atr
        return {
            "action": action,
            "atr": atr,
            "sl_distance": sl_distance,
            "tp_distance": tp_distance,
            "bar_time": int(pd.Timestamp(bar["time"]).timestamp())
            if "time" in bar
            else None,
        }


def build_strategy(name: str | None, parameters: dict):
    """Return the live adapter for ``name``.

    Unknown names fall back to the ensemble adapter, which is the historical
    behaviour and keeps stored manifests reproducible.
    """
    if name == "TrendlineBreakTrendVol":
        return TrendlineStrategy(parameters)
    return EnsembleLiveStrategy(parameters)
