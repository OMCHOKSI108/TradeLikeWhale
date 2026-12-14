"""Broker-agnostic strategy adapters shared by live and backtest callers."""

from __future__ import annotations

from strategies.adapters import EnsembleRuntime
from strategies.registry import build_runtime

LEGACY_ALIASES = {"Technical_Ensemble": "EnsembleBestStrategy"}


class EnsembleLiveStrategy(EnsembleRuntime):
    """Compatibility name retained for existing worker imports and backend.tests."""


def build_strategy(name: str | None, parameters: dict):
    """Return the registry runtime; preserve fallback only for an absent name."""
    if name is None:
        return EnsembleLiveStrategy(parameters)
    name = LEGACY_ALIASES.get(name, name)
    return build_runtime(name, parameters)
