"""Month-by-month report for the live-account trendline study.

Runs the shared-account portfolio for an explicit per-symbol configuration and
prints a markdown table with starting balance, trades, win rate, net dollars,
and the max intra-month drawdown.

The configuration that survived walk-forward (see docs/TRENDLINE_BACKTEST.md)
is the *unfiltered* M15-derived H1 strategy:

    XAUUSD H1, 5R target, breakeven at +1R, no ADX/range gate
    BTCUSD H1, 3.5R target, 1.5xATR trail from +1R, no ADX/range gate

The mandated ``trend_vol_monthly`` gate (ADX>20 + range/volume confirmation,
1.2-2.5R) failed out of sample and is intentionally *not* used here.

Nothing here touches a broker; it reads the local bid/ask CSVs only.
"""

from __future__ import annotations

import argparse

from research.backtesting.feed import load_bid_ask, resample_bid_ask
from strategies.TrendlineBreakTrendVol.python.portfolio import run_portfolio
from strategies.TrendlineBreakTrendVol.python.presets import build_monthly
from strategies.TrendlineBreakTrendVol.python.signals import prepare
from strategies.TrendlineBreakTrendVol.python.stats import summarize_portfolio

OFF = {"chop_filter": False, "min_range_atr": 0.0, "volume_mult": 0.0}
BE = {"use_trailing": False, "partial_close_r": 0.0}
TRAIL = {
    "use_trailing": True,
    "trail_start_r": 1.0,
    "trail_atr_mult": 1.5,
    "partial_close_r": 0.0,
}

# Per-symbol strategy that passed train and out-of-sample.
CONFIG = {
    "XAUUSD": {"timeframe": "60min", "rr": 5.0, "management": BE},
    "BTCUSD": {"timeframe": "60min", "rr": 3.5, "management": TRAIL},
}


def _frames(symbols, timeframe, start, end):
    out = {}
    for symbol in symbols:
        frame, _ = load_bid_ask(symbol, "15min", start=start, end=end)
        out[symbol] = frame if timeframe == "15min" else resample_bid_ask(frame, timeframe)
    return out


def build_params(symbols, balance, config=CONFIG):
    return {
        symbol: build_monthly(
            symbol,
            rr=config[symbol]["rr"],
            initial_balance=balance,
            **OFF,
            **config[symbol]["management"],
        )
        for symbol in symbols
    }


def run(symbols, balance, mode, start, end, config=CONFIG):
    frames = {
        symbol: _frames([symbol], config[symbol]["timeframe"], start, end)[symbol]
        for symbol in symbols
    }
    params = build_params(symbols, balance, config)
    prepared = {symbol: prepare(frames[symbol], params[symbol]) for symbol in symbols}
    result = run_portfolio(prepared, params, mode=mode, prepared=prepared, reset_balance=balance)
    return result, summarize_portfolio(result)


def markdown(metrics: dict) -> str:
    lines = [
        "| Month | Start $ | Trades | Win % | Net $ | Return % | PF | Max intra-month DD % | Skipped |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in metrics["monthly"]:
        skips = ", ".join(f"{k} {v}" for k, v in row["skipped"].items()) or "—"
        lines.append(
            f"| {row['month']} | {row['start_balance']:.2f} | {row['trades']} | "
            f"{row['win_rate']:.1f} | {row['net_pnl']:+.2f} | {row['return_pct']:+.2f} | "
            f"{row['profit_factor']:.2f} | {row['max_intramonth_dd_pct']:.2f} | {skips} |"
        )
    return "\n".join(lines)


def summary_line(label: str, metrics: dict) -> str:
    return (
        f"{label}: trades={metrics['total_trades']} win={metrics['win_rate']:.1f}% "
        f"PF={metrics['profit_factor']:.2f} return={metrics['total_return_pct']:+.1f}% "
        f"maxDD={metrics['max_drawdown_pct']:.1f}% green={metrics['positive_months_pct']:.1f}% "
        f"worst={metrics['worst_month_pct']:+.2f}% best={metrics['best_month_pct']:+.2f}% "
        f"skipped={metrics['skipped_by_reason']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2025-01-01")
    parser.add_argument("--end", default="2026-12-10")
    parser.add_argument("--balance", type=float, nargs="+", default=[200.0, 1000.0])
    parser.add_argument("--modes", nargs="+", default=["compound", "fixed_monthly"])
    parser.add_argument("--symbols", nargs="+", default=["XAUUSD", "BTCUSD"])
    args = parser.parse_args()
    for balance in args.balance:
        for mode in args.modes:
            result, metrics = run(args.symbols, balance, mode, args.start, args.end)
            print(f"\n## ${balance:.0f} — {mode}")
            print(summary_line(f"${balance:.0f} {mode}", metrics))
            print()
            print(markdown(metrics))


if __name__ == "__main__":
    main()
