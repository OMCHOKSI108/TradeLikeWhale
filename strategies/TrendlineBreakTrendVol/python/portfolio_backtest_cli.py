"""CLI for the multi-symbol trend-vol portfolio backtest."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace

from strategies.TrendlineBreakTrendVol.python.portfolio_backtest_data import load_symbol
from strategies.TrendlineBreakTrendVol.python.portfolio_backtest_reporting import write_portfolio_reports
from strategies.TrendlineBreakTrendVol.python.portfolio_backtest_simulation import simulate_all
from strategies.TrendlineBreakTrendVol.python.portfolio_backtest_summary import portfolio_summary


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Portfolio backtest: trend_vol on XAUUSD + BTCUSD + ETHUSD")
    parser.add_argument("--symbols", nargs="+", default=["XAUUSD", "BTCUSD", "ETHUSD"])
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--balance", type=float, default=10000.0)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--out", default="reports/portfolio_trend_vol")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    print(f"Loading data for: {args.symbols}")
    symbol_data = {}
    for symbol in args.symbols:
        try:
            frame, params = load_symbol(symbol, args.start, args.end, args.data_dir)
            params = replace(params, initial_balance=args.balance)
            symbol_data[symbol] = (frame, params)
            print(f"  {symbol}: {len(frame)} bars  {frame['ts'].iloc[0].date()} -> {frame['ts'].iloc[-1].date()}")
        except FileNotFoundError as error:
            print(f"  WARNING: {symbol}: {error} — skipping")
    if not symbol_data:
        print("No symbols loaded. Aborting.")
        return 1
    print(f"\nRunning shared-balance simulation (initial balance: ${args.balance:,.0f}) ...")
    per_results, combined_curve = simulate_all(symbol_data, args.balance)
    summary = portfolio_summary(per_results, combined_curve, args.balance)
    if not args.no_write:
        paths = write_portfolio_reports(summary, per_results, combined_curve, args.out)
        print(f"\nReports written to: {args.out}/")
        for key, path in sorted(paths.items()):
            print(f"  {key:<30} {path}")
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print("\n" + "=" * 60)
        print("PORTFOLIO SUMMARY  —  trend_vol preset")
        print("=" * 60)
        print(f"Symbols      : {', '.join(summary['symbols'])}")
        print(f"Balance      : ${summary['initial_balance']:>10,.2f}  ->  ${summary['final_balance']:>10,.2f}")
        print(f"Net profit   : ${summary['net_profit']:>+10,.2f}   ({summary['return_pct']:+.2f}%)")
        print(f"Profit factor: {summary['profit_factor']:.4f}")
        print(f"Sharpe       : {summary['sharpe']:.4f}")
        print(f"Max drawdown : ${summary['max_drawdown']:>10,.2f}   ({summary['max_drawdown_pct']:.2f}%)")
        print(f"Total trades : {summary['total_trades']}   wins {summary['wins']}  losses {summary['losses']}   win rate {summary['win_rate']:.1f}%")
        print(f"Expectancy   : ${summary['expectancy']:>+8,.2f} / trade")
        print(f"Best / worst : ${summary['best_trade']:>+8,.2f} / ${summary['worst_trade']:>+8,.2f}")
        print(f"Total R      : {summary['total_r']:+.2f}R")
        print(f"Pos months   : {summary['positive_months']}/{summary['total_months']}")
        print("Per-symbol breakdown:")
        for symbol, stats in summary["per_symbol"].items():
            print(f"  {symbol:<10} {stats.get('trades', 0):>6} trades")
        print("NOTE:", summary["data_overlap_note"])
    return 0
