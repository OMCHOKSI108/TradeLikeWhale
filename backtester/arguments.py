"""Argument parser for the simulation-only ``tlw backtest`` command line."""

from __future__ import annotations

import argparse


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description="Deterministic historical backtest (simulation only)"
    )
    result.add_argument("strategy_id", nargs="?", help="Strategy name (documented tlw syntax)")
    result.add_argument("--config", help="JSON configuration file")
    result.add_argument(
        "--all", action="store_true", help="Run every YAML strategy/symbol/timeframe"
    )
    result.add_argument("--symbol", help="BTCUSD, ETHUSD, or XAUUSD")
    result.add_argument(
        "--timeframe", "--tf", dest="timeframe", help="1min, 5min, 15min, 30min, 1hr, 4hr, 1day"
    )
    result.add_argument("--start", "--from", dest="start")
    result.add_argument("--end", "--to", dest="end")
    result.add_argument("--strategy")
    result.add_argument("--parameters")
    result.add_argument("--initial-balance", type=float)
    result.add_argument("--leverage", type=float)
    result.add_argument("--sizing", choices=["fixed", "risk_percent"])
    result.add_argument("--lot", type=float)
    result.add_argument("--risk-percent", type=float)
    result.add_argument("--spread", type=float)
    result.add_argument("--spread-bps", type=float)
    result.add_argument("--slippage-bps", type=float)
    result.add_argument("--commission-per-lot", type=float)
    result.add_argument("--funding-per-lot-per-day", type=float)
    result.add_argument("--cost-profile", choices=["paper", "mt5", "delta"])
    result.add_argument("--delay-bars", type=int)
    result.add_argument("--sl-atr", type=float)
    result.add_argument("--tp-atr", type=float)
    result.add_argument("--max-positions", type=int)
    result.add_argument("--seed", type=int)
    result.add_argument("--output")
    result.add_argument("--data-dir")
    result.add_argument("--name")
    result.add_argument("--calendar", choices=["crypto", "fx"])
    result.add_argument("--mt5-report", help="Local MT5 JSON or CSV trade export for parity")
    result.add_argument("--no-write", action="store_true")
    return result
