"""CLI entry point for ``python -m backtester`` and the ``tlw backtest`` alias."""

from __future__ import annotations

import sys

from backtester.cli import main as run_cli


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:2] == ["data", "fetch"]:
        from backend.data_feeds.cli import main as fetch_data

        return fetch_data(args)
    if len(args) >= 2 and args[:2] == ["backtest", "Luxalgo"]:
        from backtester.simple.strategy_cli import main as run_luxalgo

        return run_luxalgo(
            "Luxalgo",
            args[2:],
            symbol="XAUTUSD",
            timeframe="5min",
            prog="tlw backtest Luxalgo",
        )
    if args and args[0] == "backtest":
        args.pop(0)
    return run_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
