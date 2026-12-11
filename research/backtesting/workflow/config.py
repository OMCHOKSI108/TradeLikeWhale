"""Compatibility imports for the canonical v2 backtester configuration."""

from backtester.config import (
    BacktestConfig,
    Costs,
    Risk,
    Sizing,
    config_from_mapping,
    load_config,
    resolve_parameters,
)

__all__ = [
    "BacktestConfig",
    "Costs",
    "Risk",
    "Sizing",
    "config_from_mapping",
    "load_config",
    "resolve_parameters",
]
