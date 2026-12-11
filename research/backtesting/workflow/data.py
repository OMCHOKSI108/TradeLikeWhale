"""Compatibility imports for the canonical v2 historical data boundary."""

from backtester.data import (
    COLUMNS,
    DataUnavailable,
    History,
    load_history,
    validate_frame,
)

__all__ = ["COLUMNS", "DataUnavailable", "History", "load_history", "validate_frame"]
