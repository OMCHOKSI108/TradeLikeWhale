"""Command line for the simple backtester: ``python -m backtester.simple``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from backtester.simple.runner import RunOutcome, RunRequest, run_simple


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        prog="python -m backtester.simple",
        description="Simple deterministic backtest that shares the live decision code",
    )
    result.add_argument("--strategy", default="TrendlineBreakTrendVol")
    result.add_argument("--symbol", default="XAUUSD")
    result.add_argument("--timeframe", "--tf", dest="timeframe", default="15min")
    result.add_argument("--start", "--from", dest="start")
    result.add_argument("--end", "--to", dest="end")
    result.add_argument(
        "--split", help="Chronological boundary; metrics are reported for train and test"
    )
    result.add_argument("--initial-balance", type=float, default=10_000.0)
    result.add_argument("--sizing", choices=["fixed", "risk_percent"], default="risk_percent")
    result.add_argument("--lot", type=float, default=0.01)
    result.add_argument("--risk-percent", type=float)
    result.add_argument("--data-dir", default="data")
    result.add_argument("--output", default="simple_backtests")
    result.add_argument(
        "--parameters",
        help="JSON object or path to JSON overrides for the symbol's hyperparameters",
    )
    return result


def _parameters(value: str | None) -> dict[str, Any] | None:
    if not value:
        return None
    text = Path(value).read_text() if Path(value).is_file() else value
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise SystemExit("--parameters must be a JSON object")
    return payload


def _summary(outcome: RunOutcome) -> str:
    data = outcome.series.meta()
    lines = [
        f"run {outcome.run_id}  ({data['rows']:,} bars, {data['start']} -> {data['end']})",
        f"data {data['path']}  source={data['source']}",
    ]
    for block in outcome.blocks:
        metrics = block["metrics"]
        lines.append(
            f"{block['profile']:<5} net={metrics['net_profit']:>12.2f} "
            f"pf={metrics['profit_factor']} trades={metrics['total_trades']:>5} "
            f"maxdd={metrics['max_drawdown_pct']:.2f}%  -> {block['trades_file']}"
        )
    lines.append(f"wrote {outcome.directory}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    request = RunRequest(
        strategy=args.strategy,
        symbol=args.symbol,
        timeframe=args.timeframe,
        start=args.start,
        end=args.end,
        split=args.split,
        initial_balance=args.initial_balance,
        sizing=args.sizing,
        lot=args.lot,
        risk_percent=args.risk_percent,
        data_dir=args.data_dir,
        output=args.output,
        parameters=_parameters(args.parameters),
    )
    print(_summary(run_simple(request)))
    return 0


__all__ = ["main", "parser"]
