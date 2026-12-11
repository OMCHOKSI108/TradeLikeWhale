"""Compatibility entry point for the canonical backtester CLI."""

from backtester.cli import main, parser

__all__ = ["main", "parser"]


if __name__ == "__main__":
    raise SystemExit(main())
