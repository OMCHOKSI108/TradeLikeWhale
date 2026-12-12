"""Command line for the simple backtester: ``python -m backtester.simple``.

The per-strategy entry points under ``strategies/<Name>/python/backtest.py``
share the same parser and execution path; this module only adds ``--strategy``.
"""

from __future__ import annotations

from backtester.simple.strategy_cli import build_parser, execute


def parser():
    return build_parser(
        prog="python -m backtester.simple",
        strategy_id="TrendlineBreakTrendVol",
        symbol="XAUUSD",
        timeframe="15min",
        include_strategy=True,
    )


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    return execute(args.strategy, args)


__all__ = ["main", "parser"]
