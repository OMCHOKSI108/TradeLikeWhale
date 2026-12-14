"""Shared command line for per-strategy CSV backtests.

Every bundle exposes ``python -m strategies.<Name>.python.backtest``, which
fixes the bundle id and delegates here.  ``python -m backtester.simple`` uses
the same parser with an explicit ``--strategy``.

Hyperparameters are not embedded in this file: they are resolved from the
bundle's ``strategy.yaml`` and ``default.json`` (see
``backtester.simple.bundle.load_parameters``) and can be overridden with
``--parameters``.  ``--list-params`` prints exactly what a run would use.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from backtester.simple.bundle import load_parameters
from backtester.simple.runner import RunOutcome, RunRequest, run_simple


def add_common(
    parser: argparse.ArgumentParser, *, symbol: str, timeframe: str
) -> argparse.ArgumentParser:
    parser.add_argument("--csv", help="CSV file with open/high/low/close/volume and ts/time_utc")
    parser.add_argument("--symbol", default=symbol, help="Contract symbol, e.g. XAUUSD or BTCUSD")
    parser.add_argument("--timeframe", "--tf", dest="timeframe", default=timeframe)
    parser.add_argument("--start", "--from", dest="start", help="Inclusive start date/time (UTC)")
    parser.add_argument("--end", "--to", dest="end", help="Inclusive end date/time (UTC)")
    parser.add_argument("--split", help="Chronological boundary for train and test metrics")
    parser.add_argument("--initial-balance", type=float, default=None, help="Starting balance")
    parser.add_argument("--leverage", type=float, help="Override the contract leverage")
    parser.add_argument(
        "--maintenance-margin-rate",
        type=float,
        help="Maintenance margin as a fraction of position notional; zero disables it",
    )
    parser.add_argument("--sizing", choices=["fixed", "risk_percent"], default="risk_percent")
    parser.add_argument("--lot", type=float, default=0.01)
    parser.add_argument("--risk-percent", type=float)
    parser.add_argument(
        "--max-loss-per-trade",
        type=float,
        default=0.0,
        help="Maximum modeled stop-loss risk in account currency; smaller strategy risk is preserved",
    )
    parser.add_argument("--broker", choices=["mt5", "delta", "both"], default="both")
    parser.add_argument(
        "--weekon",
        action="store_true",
        default=None,
        help="Block new entries on weekends (Saturday 00:00 UTC until Monday 00:00 UTC)",
    )
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output", default="strategies")
    parser.add_argument(
        "--parameters",
        help="JSON object or path to JSON overrides for the symbol's hyperparameters",
    )
    parser.add_argument(
        "--list-params",
        action="store_true",
        help="Print the resolved hyperparameters for this symbol and exit",
    )
    return parser


def build_parser(
    *,
    prog: str,
    strategy_id: str | None = None,
    symbol: str = "XAUUSD",
    timeframe: str = "15min",
    include_strategy: bool = False,
) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Deterministic backtest that shares the live strategy decision code",
    )
    if include_strategy:
        parser.add_argument("--strategy", default=strategy_id or "TrendlineBreakTrendVol")
    return add_common(parser, symbol=symbol, timeframe=timeframe)


def _parameters(value: str | None) -> dict[str, Any] | None:
    if not value:
        return None
    path = Path(value)
    text = path.read_text() if path.is_file() else value
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise SystemExit("--parameters must be a JSON object")
    return payload


def format_points(value: Any) -> str:
    """Format signed point totals like '+850' or '-220.5'."""
    num = round(float(value or 0.0), 2)
    if abs(num) < 1e-9:
        return "+0"
    return f"{num:+.2f}".rstrip("0").rstrip(".")


def summary(outcome: RunOutcome) -> str:
    data = outcome.series.meta()
    lines = [
        f"run {outcome.run_id}  ({data['rows']:,} bars, {data['start']} -> {data['end']})",
        f"data {data['path']}  source={data['source']}",
    ]
    for block in outcome.blocks:
        metrics = block["metrics"]
        pts = format_points(metrics.get("total_points"))
        lines.append(
            f"{block['profile']:<5} bal={metrics['final_equity']:>10.2f} "
            f"net={metrics['net_profit']:>10.2f} "
            f"pf={metrics['profit_factor']} trades={metrics['total_trades']:>5} "
            f"maxdd={metrics['max_drawdown_pct']:.2f}%  -> {block['trades_file']}"
        )
        lines.append(f"  [{block['profile']}] PNL in points => {pts}")
    lines.append(f"wrote {outcome.directory}")
    return "\n".join(lines)


def _resolve_cli_options(
    strategy_id: str, args: argparse.Namespace, overrides: dict[str, Any] | None
) -> tuple[float, bool]:
    defaults = load_parameters(strategy_id, args.symbol, None, args.timeframe)
    if args.initial_balance is not None:
        initial = float(args.initial_balance)
    elif overrides and overrides.get("initial_balance") is not None:
        initial = float(overrides["initial_balance"])
    else:
        initial = float(defaults.get("initial_balance", 10_000.0))

    if args.weekon is not None:
        weekon = bool(args.weekon)
    elif overrides and "weekon" in overrides:
        weekon = bool(overrides["weekon"])
    else:
        weekon = bool(defaults.get("weekon", False))
    return initial, weekon


def _resolve_initial_balance(
    strategy_id: str, symbol: str, timeframe: str, explicit: float | None, overrides: dict[str, Any] | None
) -> float:
    ns = argparse.Namespace(symbol=symbol, timeframe=timeframe, initial_balance=explicit, weekon=None)
    return _resolve_cli_options(strategy_id, ns, overrides)[0]


def execute(strategy_id: str, args: argparse.Namespace) -> int:
    overrides = _parameters(args.parameters)
    if args.weekon is not None:
        overrides = {**(overrides or {}), "weekon": bool(args.weekon)}
    if args.list_params:
        params = load_parameters(strategy_id, args.symbol, overrides, args.timeframe)
        payload = {"strategy": strategy_id, "symbol": args.symbol, "timeframe": args.timeframe, "parameters": params}
        print(json.dumps(payload, indent=2, sort_keys=True, default=str))
        return 0
    initial_balance, weekon = _resolve_cli_options(strategy_id, args, overrides)
    request = RunRequest(
        strategy=strategy_id, symbol=args.symbol, timeframe=args.timeframe, start=args.start,
        end=args.end, split=args.split, initial_balance=initial_balance, leverage=args.leverage,
        maintenance_margin_rate=args.maintenance_margin_rate, sizing=args.sizing, lot=args.lot,
        risk_percent=args.risk_percent, max_loss_per_trade=args.max_loss_per_trade,
        broker=args.broker, data_dir=args.data_dir, output=args.output, parameters=overrides,
        csv=args.csv, weekon=weekon,
    )
    print(summary(run_simple(request)))
    return 0


def main(
    strategy_id: str,
    argv: list[str] | None = None,
    *,
    symbol: str = "XAUUSD",
    timeframe: str = "15min",
    prog: str | None = None,
) -> int:
    parser = build_parser(
        prog=prog or f"python -m strategies.{strategy_id}.python.backtest",
        strategy_id=strategy_id,
        symbol=symbol,
        timeframe=timeframe,
    )
    return execute(strategy_id, parser.parse_args(argv))


__all__ = ["add_common", "build_parser", "execute", "format_points", "main", "summary"]
