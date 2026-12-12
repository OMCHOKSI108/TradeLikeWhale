"""Backtest MomentumBreakoutV1 from a CSV over a date range.

Hyperparameters come from ``strategies/MomentumBreakoutV1/default.json`` and
``strategy.yaml`` (per symbol).  Inspect them with ``--list-params`` and override
them with ``--parameters``.

Usage::

    python -m strategies.MomentumBreakoutV1.python.backtest \
        --csv data/mt5/history_2016_2026/EURUSD/15min.csv \
        --symbol EURUSD --timeframe 15min \
        --from 2022-05-04 --to 2026-12-01

The decision code is the bundle's own live runtime; this file only wires the
CSV, range and fee regimes to the simple engine.
"""

from __future__ import annotations

import sys

from backtester.simple.strategy_cli import main

STRATEGY_ID = "MomentumBreakoutV1"
DEFAULT_SYMBOL = "EURUSD"
DEFAULT_TIMEFRAME = "15min"

if __name__ == "__main__":
    raise SystemExit(
        main(
            STRATEGY_ID,
            sys.argv[1:],
            symbol=DEFAULT_SYMBOL,
            timeframe=DEFAULT_TIMEFRAME,
        )
    )
