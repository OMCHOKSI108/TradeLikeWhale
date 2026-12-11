"""Compatibility façade for the multi-symbol trend-vol portfolio backtest."""

from __future__ import annotations

from research.backtesting.trendline.bar import Bar as _Bar
from research.backtesting.trendline.portfolio_backtest_cli import main as _cli_main
from research.backtesting.trendline.portfolio_backtest_cli import parse as _parse
from research.backtesting.trendline.portfolio_backtest_data import (
    add_synthetic_ask as _add_synthetic_ask,
)
from research.backtesting.trendline.portfolio_backtest_data import (
    load_frame_raw as _load_frame_raw,
)
from research.backtesting.trendline.portfolio_backtest_data import (
    load_symbol,
)
from research.backtesting.trendline.portfolio_backtest_reporting import (
    write_portfolio_reports as _write_portfolio_reports,
)
from research.backtesting.trendline.portfolio_backtest_simulation import (
    simulate_all as _simulate_all,
)
from research.backtesting.trendline.portfolio_backtest_summary import (
    portfolio_summary as _portfolio_summary,
)

TREND_VOL_OVERRIDES = {"trend_filter": "htf_ema", "rr": 4.0, "min_atr_pct": 0.12}

__all__ = [
    "TREND_VOL_OVERRIDES",
    "_Bar",
    "_add_synthetic_ask",
    "_load_frame_raw",
    "_parse",
    "_portfolio_summary",
    "_simulate_all",
    "_write_portfolio_reports",
    "load_symbol",
    "main",
]


def main(argv: list[str] | None = None) -> int:
    return _cli_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
