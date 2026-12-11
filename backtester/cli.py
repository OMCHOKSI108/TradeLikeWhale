"""Command-line entry point for deterministic simulation-only backtests."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from backtester.batch import run_all
from backtester.config import config_from_mapping
from backtester.costs import load_cost_profile
from backtester.engine import run
from backtester.parity import compare_trades, load_trade_export
from backtester.report import normalize, write_reports
from strategies.registry import names, spec


def _load(path: str | None) -> dict:
    return json.loads(Path(path).read_text()) if path else {}


def _config(args: argparse.Namespace, base: dict | None = None):
    data = {**(base or {}), **_load(args.config)}
    for field in ("symbol", "timeframe", "start", "end", "strategy", "seed"):
        value = getattr(args, field)
        if value is not None:
            data[field] = value
    if args.strategy_id is not None and not base:
        data["strategy"] = args.strategy_id
    if args.parameters:
        data["parameters"] = json.loads(args.parameters)
    if args.initial_balance is not None:
        data["initial_balance"] = args.initial_balance
    if args.max_positions is not None:
        data["max_positions"] = args.max_positions
    if args.output:
        data["output_dir"] = args.output
    if args.data_dir:
        data["data_dir"] = args.data_dir
    sizing = data.setdefault("sizing", {})
    if args.sizing:
        sizing["mode"] = args.sizing
    if args.lot is not None:
        sizing["lot"] = args.lot
    if args.risk_percent is not None:
        sizing["risk_percent"] = args.risk_percent
    costs = data.setdefault("costs", {})
    if args.cost_profile:
        data["cost_profile"] = args.cost_profile
        costs.update(load_cost_profile(args.cost_profile))
    for field in (
        "spread",
        "spread_bps",
        "slippage_bps",
        "commission_per_lot",
        "funding_per_lot_per_day",
        "delay_bars",
    ):
        value = getattr(args, field)
        if value is not None:
            costs[field] = value
    risk = data.setdefault("risk", {})
    if args.sl_atr is not None:
        risk["sl_atr"] = args.sl_atr
    if args.tp_atr is not None:
        risk["tp_atr"] = args.tp_atr
    return config_from_mapping(data)


def _all_plan(args: argparse.Namespace):
    configs, errors = [], []
    selected = [args.strategy_id] if args.strategy_id else names()
    for name in selected:
        try:
            document = spec(name)
        except ValueError as error:
            errors.append(f"{name}: {error}")
            continue
        for symbol in document.get("symbols", []):
            for timeframe in document.get("timeframes", []):
                try:
                    configs.append(
                        _config(
                            args,
                            {
                                "strategy": name,
                                "symbol": symbol,
                                "timeframe": timeframe,
                            },
                        )
                    )
                except ValueError as error:
                    errors.append(f"{name}/{symbol}/{timeframe}: {error}")
    return configs, errors


def all_configs(args: argparse.Namespace):
    """Expand every YAML bundle that has a verified backtester contract."""
    return _all_plan(args)[0]


def all_config_errors(args: argparse.Namespace) -> list[str]:
    """Return explicit reasons why a YAML combination cannot be backtested."""
    return _all_plan(args)[1]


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


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.all:
        if (
            args.config
            or args.symbol
            or args.timeframe
            or args.strategy
            or args.strategy_id
            or args.mt5_report
            or args.name
        ):
            parser().error("--all cannot be combined with a single-run selector or MT5 report")
        configs, errors = _all_plan(args)
        run_all(args, configs, errors)
        for error in errors:
            print(f"SKIPPED: {error}")
        return 2 if errors else 0
    if args.strategy_id and args.symbol is None and args.timeframe is None:
        configs, errors = _all_plan(args)
        run_all(args, configs, errors)
        for error in errors:
            print(f"SKIPPED: {error}")
        return 2 if errors else 0
    config = _config(args)
    return _run_one(args, config)


def _run_one(args: argparse.Namespace, config) -> int:
    result = run(config)
    calendar = args.calendar or ("crypto" if config.symbol.startswith(("BTC", "ETH")) else "fx")
    parity = None
    if args.mt5_report:
        parity = compare_trades(
            [normalize(trade) for trade in result.trades],
            load_trade_export(args.mt5_report),
        )
    paths = (
        None if args.no_write else write_reports(result, calendar, name=args.name, parity=parity)
    )
    metrics = result.metrics
    print(f"{config.symbol} {config.timeframe} {result.history.start} -> {result.history.end}")
    print(
        f"rows={result.history.rows} trades={metrics['total_trades']} rejected={metrics['rejected_orders']}"
    )
    print(
        f"net_profit={metrics['net_profit']} return_pct={metrics['total_return_pct']} max_dd_pct={metrics['max_drawdown_pct']} sharpe={metrics['sharpe']}"
    )
    if paths:
        print(f"report={paths['report']}")
        print(f"equity={paths['equity']} drawdown={paths['drawdown']} trades={paths['trades']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
