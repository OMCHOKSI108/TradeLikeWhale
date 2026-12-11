"""Command line entry point for the BoomingBulls PDHL backtest.

    python -m research.backtesting.pdhl.cli \
        --symbol XAUUSD --start 2023-01-01 --end 2026-12-08

Writes reports/pdhl_xauusd_<timeframe>/ by default unless --out is given.
Simulation only: reads the local CSV, never the broker.
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from research.backtesting.artefacts import bucket, equity_series, extremes
from research.backtesting.contract_specs import spec_for
from research.backtesting.feed import load_bid_ask
from research.backtesting.pdhl.params import build, with_contract
from research.backtesting.pdhl.simulate import run
from strategies.TrendlineBreakTrendVol.python.stats import summarize


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BoomingBulls PDHL (simulation only)")
    parser.add_argument("--symbol", default="XAUUSD")
    parser.add_argument("--timeframe", default="15min")
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--initial-balance", type=float, default=10_000.0)
    parser.add_argument("--risk-percent", type=float, default=1.0)
    parser.add_argument("--fixed-lot", type=float, default=None)
    parser.add_argument("--rr", type=float, default=3.0)
    parser.add_argument("--ema-period", type=int, default=50)
    parser.add_argument("--ema-slope-bars", type=int, default=3)
    parser.add_argument("--confirm-bars", type=int, default=6)
    parser.add_argument("--sweep-buffer-atr", type=float, default=0.10)
    parser.add_argument("--trail-lock", type=float, default=0.5)
    parser.add_argument("--trail-trigger-r", type=float, default=0.5)
    parser.add_argument("--slippage-points", type=float, default=2.0)
    parser.add_argument("--commission-per-lot", type=float, default=0.0)
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    overrides = {
        "initial_balance": args.initial_balance,
        "risk_percent": args.risk_percent,
        "rr": args.rr,
        "ema_period": args.ema_period,
        "ema_slope_bars": args.ema_slope_bars,
        "confirm_bars": args.confirm_bars,
        "sweep_buffer_atr": args.sweep_buffer_atr,
        "trail_lock": args.trail_lock,
        "trail_trigger_r": args.trail_trigger_r,
        "slippage_points": args.slippage_points,
        "commission_per_lot": args.commission_per_lot,
    }
    if args.fixed_lot is not None:
        overrides["use_risk"] = False
        overrides["fixed_lot"] = args.fixed_lot
    params = with_contract(build(**overrides), args.symbol, spec_for(args.symbol))

    frame, path = load_bid_ask(args.symbol, args.timeframe, args.start, args.end)
    result = run(frame, params)
    summary = summarize(result)
    summary["strategy"] = "BoomingBulls PDHL"
    summary["timeframe"] = args.timeframe

    if not args.no_write:
        out = Path(args.out or f"reports/pdhl_{args.symbol.lower()}_{args.timeframe}")
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
        pd.DataFrame([asdict(trade) for trade in result.trades]).to_csv(
            out / "trades.csv", index=False
        )
        pd.DataFrame(result.equity_curve).to_csv(out / "equity.csv", index=False)
        (out / "buckets.json").write_text(
            json.dumps(
                {
                    "yearly": bucket(result.trades, lambda t: t.exit_time[:4]),
                    "daily": bucket(result.trades, lambda t: t.exit_time[:10]),
                    "extremes": extremes(result.trades),
                    "equity": equity_series(result.equity_curve),
                },
                indent=2,
                default=str,
            )
        )
        print(f"data : {path} ({summary['rows']} bars)")
        print(f"wrote: {out}/")

    if args.json:
        print(json.dumps(summary, indent=2, default=str))
    else:
        print(
            f"{summary['strategy']} {summary['symbol']} {summary['timeframe']} "
            f"{summary['data_start']} -> {summary['data_end']}"
        )
        print(
            f"trades {summary['total_trades']}  net {summary['net_profit']:.2f} "
            f"({summary['return_pct']:.2f}%)  PF {summary['profit_factor']:.4f}  "
            f"win {summary['win_rate']:.2f}%  maxDD {summary['max_drawdown_pct']:.2f}%  "
            f"sharpe {summary['sharpe']:.2f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
