"""CLI: python -m strategies.TrendlineBreakTrendVol.python.cli --start ... --end ..."""

import argparse
import json

from strategies.TrendlineBreakTrendVol.python.data import load_frame
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.presets import PRESETS
from strategies.TrendlineBreakTrendVol.python.presets import build as build_preset
from strategies.TrendlineBreakTrendVol.python.report import write_reports
from strategies.TrendlineBreakTrendVol.python.simulate import run
from strategies.TrendlineBreakTrendVol.python.stats import summarize


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="TrendlineBreakEA backtest (simulation only)")
    p.add_argument("--symbol", default="XAUUSD")
    p.add_argument("--timeframe", default="15min")
    p.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="ea_default",
        help="Named parameter set; individual flags still override it",
    )
    p.add_argument("--start", default=None)
    p.add_argument("--end", default=None)
    p.add_argument("--data-dir", default=None)
    p.add_argument("--out", default=None)
    p.add_argument("--no-write", action="store_true")
    p.add_argument("--json", action="store_true", help="Print the full summary JSON")
    p.add_argument("--rr", type=float, default=None)
    p.add_argument("--risk-percent", type=float, default=None)
    p.add_argument("--max-loss-per-trade", type=float, default=None)
    p.add_argument("--fixed-lot", type=float, default=None)
    p.add_argument("--use-risk", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--sl-mode", choices=["atr", "swing", "candle"], default=None)
    p.add_argument(
        "--trend-filter", choices=["off", "adx", "ema", "adx_ema", "htf_ema"], default=None
    )
    p.add_argument("--adx-min", type=float, default=None)
    p.add_argument("--initial-balance", type=float, default=None)
    p.add_argument("--slippage-points", type=float, default=None)
    p.add_argument("--commission-per-lot", type=float, default=None)
    p.add_argument("--max-spread-points", type=float, default=None)
    p.add_argument("--confirm-atr", type=float, default=None)
    p.add_argument("--min-atr-pct", type=float, default=None)
    p.add_argument("--max-risk-atr", type=float, default=None)
    p.add_argument("--breakeven-r", type=float, default=None)
    p.add_argument("--trail-start-r", type=float, default=None)
    p.add_argument("--trail-atr-mult", type=float, default=None)
    p.add_argument("--use-breakeven", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--use-trailing", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--allow-buy", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--allow-sell", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument(
        "--no-trade-weekdays",
        default=None,
        help="Comma-separated UTC weekdays to block (0=Mon .. 6=Sun)",
    )
    return p


def _params(args: argparse.Namespace) -> TrendlineParams:
    changes = {}
    for name in (
        "rr",
        "risk_percent",
        "max_loss_per_trade",
        "fixed_lot",
        "use_risk",
        "sl_mode",
        "trend_filter",
        "adx_min",
        "initial_balance",
        "slippage_points",
        "commission_per_lot",
        "max_spread_points",
        "confirm_atr",
        "min_atr_pct",
        "max_risk_atr",
        "breakeven_r",
        "trail_start_r",
        "trail_atr_mult",
        "use_breakeven",
        "use_trailing",
        "allow_buy",
        "allow_sell",
    ):
        value = getattr(args, name)
        if value is not None:
            changes[name] = value
    if args.no_trade_weekdays is not None:
        changes["no_trade_weekdays"] = tuple(
            sorted({int(part) for part in args.no_trade_weekdays.split(",") if part.strip()})
        )
    return build_preset(args.preset, **changes)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    params = _params(args)
    out = args.out
    if out is None:
        suffix = "" if args.preset == "ea_default" else f"_{args.preset}"
        out = f"reports/trendline_xauusd_m15{suffix}"
    frame, path = load_frame(
        args.symbol, args.timeframe, start=args.start, end=args.end, data_dir=args.data_dir
    )
    result = run(frame, params)
    summary = summarize(result)
    summary["data_file"] = str(path)
    summary["preset"] = args.preset
    summary["costs"] = {
        "slippage_points": params.slippage_points,
        "commission_per_lot": params.commission_per_lot,
        "spread": "bid/ask bars from source; no extra spread added",
        "initial_balance": params.initial_balance,
        "risk_percent": params.risk_percent,
        "max_loss_per_trade": params.max_loss_per_trade,
        "fixed_lot": params.fixed_lot,
    }
    if not args.no_write:
        paths = write_reports(result, summary, out)
        summary["reports"] = {key: str(value) for key, value in paths.items()}
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(
            f"{summary['symbol']} {summary['timeframe']} {summary['data_start']} -> "
            f"{summary['data_end']} rows={summary['rows']} trades={summary['total_trades']}"
        )
        print(
            f"net={summary['net_profit']:.2f} return={summary['return_pct']:.2f}% "
            f"max_dd={summary['max_drawdown_pct']:.2f}% win_rate={summary['win_rate']:.1f}% "
            f"pf={summary['profit_factor']:.2f} max_losing_streak={summary['max_losing_streak']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
