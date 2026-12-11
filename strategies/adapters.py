"""Shared strategy adapters used by bundle entry points and live callers."""

from __future__ import annotations

import math

import pandas as pd

from core.strategies.ensemble.implementation import EnsembleStrategy


class EnsembleLiveStrategy:
    """Closed-bar adapter around the authoritative ensemble implementation."""

    def __init__(self, parameters: dict) -> None:
        self.parameters = parameters or {}
        self.strategy = EnsembleStrategy(config=self.parameters)

    def signal(self, row) -> tuple[str, float]:
        return self.strategy.generate_signal(row)

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Prepare indicators through the bundle's authoritative strategy."""
        return self.strategy.prepare_data(frame)

    def decide(self, frame: pd.DataFrame) -> dict:
        if len(frame) < 3:
            return {"action": "HOLD"}
        bar = self.strategy.prepare_data(frame).iloc[-2]
        action, _ = self.signal(bar)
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


EnsembleRuntime = EnsembleLiveStrategy
