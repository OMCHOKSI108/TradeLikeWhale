"""Simulation-safe historical data fetch command."""

from __future__ import annotations

import argparse
import os
from datetime import UTC, datetime
from pathlib import Path

from backend.data_feeds.delta_feed import DeltaDataFeed
from backend.data_feeds.export import write_candles
from backend.data_feeds.mt5_feed import Mt5DataFeed


def _timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch canonical UTC candle data")
    subparsers = parser.add_subparsers(dest="command", required=True)
    data = subparsers.add_parser("data")
    data_subparsers = data.add_subparsers(dest="data_command", required=True)
    fetch = data_subparsers.add_parser("fetch")
    fetch.add_argument("--source", choices=["mt5", "delta"], required=True)
    fetch.add_argument("--symbol", required=True)
    fetch.add_argument("--tf", "--timeframe", dest="timeframe", required=True)
    fetch.add_argument("--from", dest="start")
    fetch.add_argument("--to", dest="end")
    fetch.add_argument("--data-dir", default="data")
    fetch.add_argument("--output")
    fetch.add_argument("--overwrite", action="store_true")
    return parser


def _broker_feed(source: str):
    if source == "delta":
        from backend.brokers.delta.broker import DeltaBroker

        return DeltaDataFeed(
            DeltaBroker(
                os.getenv("DELTA_BASE_URL", os.getenv("DELTA_API_URL", "")),
                os.getenv("DELTA_API_KEY", ""),
                os.getenv("DELTA_API_SECRET", ""),
                os.getenv("DELTA_ACCOUNT_ID", ""),
            )
        )
    from backend.brokers.mt5.client.broker import GatewayBroker

    return Mt5DataFeed(
        GatewayBroker(os.getenv("MT5_GATEWAY_URL", ""), os.getenv("MT5_GATEWAY_TOKEN", ""))
    )


def main(argv: list[str] | None = None, *, feed=None) -> int:
    args = _parser().parse_args(argv)
    if args.command != "data" or args.data_command != "fetch":
        raise ValueError("Unsupported command")
    destination = Path(
        args.output or Path(args.data_dir) / args.source / args.symbol / f"{args.timeframe}.csv"
    )
    active_feed = feed or _broker_feed(args.source)
    candles = active_feed.history(
        args.symbol, args.timeframe, start=_timestamp(args.start), end=_timestamp(args.end)
    )
    write_candles(destination, candles, overwrite=args.overwrite)
    print(f"wrote {len(candles)} candles to {destination}")
    return 0
