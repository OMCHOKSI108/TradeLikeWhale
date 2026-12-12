"""Backtest TrendFollowerDCA from a CSV over a date range.

Hyperparameters come from ``strategies/TrendFollowerDCA/default.json`` and
``strategy.yaml`` (per symbol).  Inspect them with ``--list-params`` and override
them with ``--parameters``.

Usage::

    python -m strategies.TrendFollowerDCA.python.backtest \
        --csv data/mt5/history_2016_2026/BTCUSD/1hr.csv \
        --symbol BTCUSD --timeframe 1hr \
        --from 2016-01-01 --to 2026-12-01

The decision code is the bundle's own live runtime; this file only wires the
CSV, range and fee regimes to the simple engine.
"""

from __future__ import annotations

import sys

from backtester.simple.strategy_cli import main

STRATEGY_ID = "TrendFollowerDCA"
DEFAULT_SYMBOL = "BTCUSD"
DEFAULT_TIMEFRAME = "1hr"

if __name__ == "__main__":
    raise SystemExit(
        main(
            STRATEGY_ID,
            sys.argv[1:],
            symbol=DEFAULT_SYMBOL,
            timeframe=DEFAULT_TIMEFRAME,
        )
    )
