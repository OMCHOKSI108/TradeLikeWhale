"""Centralized CLI for monthly-reset Advanced backtests across any strategy."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from backtester.advanced.models import AdvancedConfig
from backtester.advanced.runner import run_advanced
from backtester.simple.bundle import load_parameters


def _parse_parameters(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    path = Path(value)
    text = path.read_text() if path.is_file() else value
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise SystemExit("--parameters must be a JSON object")
    return payload


def _merge_luxalgo_flags(args: argparse.Namespace, overrides: dict[str, Any]) -> dict[str, Any]:
    merged = dict(overrides)
    if args.length is not None:
        merged["length"] = args.length
    if args.mult is not None:
        merged["mult"] = args.mult
    if args.calc_method is not None:
        merged["slope_method"] = args.calc_method.lower()
    if args.stop_atr_mult is not None:
        merged["sl_atr"] = args.stop_atr_mult
    if args.risk_reward is not None:
        sl_atr = float(merged.get("sl_atr", args.stop_atr_mult or 1.5))
        merged["tp_atr"] = sl_atr * args.risk_reward
    return merged


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m backtester.advanced.cli",
        description="Monthly-reset Advanced backtest for any registered strategy bundle",
    )
    parser.add_argument("--strategy", default="Luxalgo", help="Registered strategy bundle id")
    parser.add_argument("--symbol", default="XAUTUSD", help="Contract symbol, e.g. XAUUSD, BTCUSD")
    parser.add_argument("--timeframe", "--tf", dest="timeframe", default="5min")
    parser.add_argument("--csv", help="Explicit OHLCV CSV file path")
    parser.add_argument("--start", "--from", dest="start", help="Inclusive UTC start date/time")
    parser.add_argument("--end", "--to", dest="end", help="Inclusive UTC end date/time")
    parser.add_argument("--broker", choices=["mt5", "delta", "both"], default="delta")
    parser.add_argument("--sizing", choices=["fixed", "risk_percent"], default="risk_percent")
    parser.add_argument("--lot", type=float, default=0.01)
    parser.add_argument("--initial-balance", type=float, default=100.0)
    parser.add_argument("--monthly-reset-balance", type=float)
    parser.add_argument("--max-loss-per-trade", type=float, default=5.0)
    parser.add_argument("--risk-percent", type=float, default=5.0)
    parser.add_argument("--leverage", type=float)
    parser.add_argument("--maintenance-margin-rate", type=float)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output", default="strategies")
    parser.add_argument("--parameters", help="JSON object or path to hyperparameter overrides")
    parser.add_argument("--list-params", action="store_true", help="Print resolved parameters")
    parser.add_argument("--length", type=int)
    parser.add_argument("--mult", type=float)
    parser.add_argument("--calc-method", choices=["Atr", "Stdev", "Linreg"])
    parser.add_argument("--stop-atr-mult", type=float)
    parser.add_argument("--risk-reward", type=float)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    overrides = _merge_luxalgo_flags(args, _parse_parameters(args.parameters))
    if args.list_params:
        params = load_parameters(args.strategy, args.symbol, overrides or None, args.timeframe)
        print(
            json.dumps(
                {
                    "strategy": args.strategy,
                    "symbol": args.symbol,
                    "timeframe": args.timeframe,
                    "parameters": params,
                },
                indent=2,
                sort_keys=True,
                default=str,
            )
        )
        return 0
    reset_balance = (
        args.monthly_reset_balance
        if args.monthly_reset_balance is not None
        else args.initial_balance
    )
    config = AdvancedConfig(
        strategy=args.strategy,
        sizing=args.sizing,
        lot=args.lot,
        risk_percent=args.risk_percent,
        initial_balance=args.initial_balance,
        max_loss_per_trade=args.max_loss_per_trade,
        monthly_reset_balance=reset_balance,
        leverage=args.leverage,
        maintenance_margin_rate=args.maintenance_margin_rate,
        broker=args.broker,
        parameters=overrides or None,
        start=args.start,
        end=args.end,
        csv=args.csv,
    )
    directory, summary = run_advanced(
        symbol=args.symbol,
        timeframe=args.timeframe,
        config=config,
        data_dir=args.data_dir,
        output=args.output,
    )
    if "regimes" in summary:
        for profile, block in summary["regimes"].items():
            print(
                f"Advanced {args.strategy} [{profile}] {args.symbol} {args.timeframe}: "
                f"overall={block['overall_profit_loss']:.2f} trades={block['total_trades']} "
                f"-> {block['canonical_trades_file']}"
            )
    else:
        print(
            f"Advanced {args.strategy} [{summary['broker']}] {args.symbol} {args.timeframe}: "
            f"overall={summary['overall_profit_loss']:.2f} trades={summary['total_trades']} "
            f"-> {summary['canonical_trades_file']}"
        )
    print(f"wrote {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["build_parser", "main"]
