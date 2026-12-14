"""CLI for Advanced monthly-reset LuxAlgo Delta backtests."""

from __future__ import annotations

import argparse

from backtester.advanced.models import LuxAlgoAdvancedConfig
from backtester.advanced.runner import run_advanced


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m backtester.advanced.cli")
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", choices=["5min", "15min"], required=True)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output", default="advanced_backtests")
    parser.add_argument("--initial-balance", type=float, default=100.0)
    parser.add_argument("--max-loss-per-trade", type=float, default=5.0)
    parser.add_argument("--risk-percent", type=float, default=5.0)
    parser.add_argument("--length", type=int, default=14)
    parser.add_argument("--mult", type=float, default=1.0)
    parser.add_argument("--calc-method", choices=["Atr", "Stdev", "Linreg"], default="Atr")
    parser.add_argument("--stop-atr-mult", type=float, default=1.5)
    parser.add_argument("--risk-reward", type=float, default=5.0)
    args = parser.parse_args(argv)
    config = LuxAlgoAdvancedConfig(
        length=args.length,
        mult=args.mult,
        calc_method=args.calc_method,
        stop_atr_mult=args.stop_atr_mult,
        risk_reward=args.risk_reward,
        risk_percent=args.risk_percent,
        initial_balance=args.initial_balance,
        max_loss_per_trade=args.max_loss_per_trade,
        monthly_reset_balance=args.initial_balance,
    )
    directory, summary = run_advanced(
        symbol=args.symbol,
        timeframe=args.timeframe,
        config=config,
        data_dir=args.data_dir,
        output=args.output,
    )
    print(
        f"Advanced LUXALGO {args.symbol} {args.timeframe}: "
        f"overall={summary['overall_profit_loss']:.2f} "
        f"trades={summary['total_trades']} -> {directory}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["main"]
