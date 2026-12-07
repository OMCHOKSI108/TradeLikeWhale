"""Command line entry point: python -m research.backtesting.workflow.cli ..."""

import argparse
import json
from pathlib import Path

from research.backtesting.workflow.config import config_from_mapping
from research.backtesting.workflow.engine import run
from research.backtesting.workflow.report import write_reports


def _load(path: str | None) -> dict:
    return json.loads(Path(path).read_text()) if path else {}


def _config(args: argparse.Namespace):
    data = _load(args.config)
    for field in ("symbol", "timeframe", "start", "end", "strategy", "seed"):
        value = getattr(args, field)
        if value is not None:
            data[field] = value
    if args.parameters:
        data["parameters"] = json.loads(args.parameters)
    if args.initial_balance is not None:
        data["initial_balance"] = args.initial_balance
    if args.max_positions is not None:
        data["max_positions"] = args.max_positions
    if args.output:
        data["output_dir"] = args.output
    sizing = data.setdefault("sizing", {})
    if args.sizing:
        sizing["mode"] = args.sizing
    if args.lot is not None:
        sizing["lot"] = args.lot
    if args.risk_percent is not None:
        sizing["risk_percent"] = args.risk_percent
    costs = data.setdefault("costs", {})
    if args.spread is not None:
        costs["spread"] = args.spread
    if args.spread_bps is not None:
        costs["spread_bps"] = args.spread_bps
    if args.slippage_bps is not None:
        costs["slippage_bps"] = args.slippage_bps
    if args.commission_per_lot is not None:
        costs["commission_per_lot"] = args.commission_per_lot
    if args.delay_bars is not None:
        costs["delay_bars"] = args.delay_bars
    if args.sl_atr is not None:
        data.setdefault("risk", {})["sl_atr"] = args.sl_atr
    if args.tp_atr is not None:
        data.setdefault("risk", {})["tp_atr"] = args.tp_atr
    return config_from_mapping(data)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Deterministic historical backtest (simulation only)")
    result.add_argument("--config", help="JSON configuration file")
    result.add_argument("--symbol", help="BTCUSD, ETHUSD, or XAUUSD")
    result.add_argument("--timeframe", help="1min, 5min, 15min, 30min, 1hr, 4hr, 1day")
    result.add_argument("--start", help="UTC start timestamp")
    result.add_argument("--end", help="UTC end timestamp")
    result.add_argument("--strategy", help="Preset name providing symbol parameters")
    result.add_argument("--parameters", help="JSON object of strategy parameter overrides")
    result.add_argument("--initial-balance", type=float)
    result.add_argument("--sizing", choices=["fixed", "risk_percent"])
    result.add_argument("--lot", type=float)
    result.add_argument("--risk-percent", type=float)
    result.add_argument("--spread", type=float, help="Absolute spread in price units")
    result.add_argument("--spread-bps", type=float)
    result.add_argument("--slippage-bps", type=float)
    result.add_argument("--commission-per-lot", type=float)
    result.add_argument("--delay-bars", type=int)
    result.add_argument("--sl-atr", type=float)
    result.add_argument("--tp-atr", type=float)
    result.add_argument("--max-positions", type=int)
    result.add_argument("--seed", type=int)
    result.add_argument("--output", help="Report directory (default: reports)")
    result.add_argument("--name", help="Report file stem")
    result.add_argument("--calendar", choices=["crypto", "fx"])
    result.add_argument("--no-write", action="store_true")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    config = _config(args)
    result = run(config)
    calendar = args.calendar or (
        "crypto" if config.symbol.startswith(("BTC", "ETH")) else "fx"
    )
    paths = None if args.no_write else write_reports(result, calendar, name=args.name)
    metrics = result.metrics
    print(f"{config.symbol} {config.timeframe} {result.history.start} -> {result.history.end}")
    print(f"rows={result.history.rows} trades={metrics['total_trades']} "
          f"rejected={metrics['rejected_orders']}")
    print(f"net_profit={metrics['net_profit']} return_pct={metrics['total_return_pct']} "
          f"max_dd_pct={metrics['max_drawdown_pct']} sharpe={metrics['sharpe']}")
    if paths:
        print(f"report={paths['report']}")
        print(f"equity={paths['equity']} drawdown={paths['drawdown']} trades={paths['trades']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
