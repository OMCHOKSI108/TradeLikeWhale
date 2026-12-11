"""Fetch Delta Exchange OHLC candles for the trendline backtester.

Delta returns at most 2,000 candles per request. This utility pages through the
public REST endpoint and writes the bid/ask-shaped CSV expected by the existing
trendline engine. Delta's candle endpoint provides one OHLC stream, so ask bars
are equal to the candle bars and the resulting test models zero spread.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

API = "https://api.india.delta.exchange/v2/history/candles"
FIELDS = [
    "ts", "open", "high", "low", "close", "volume",
    "ask_open", "ask_high", "ask_low", "ask_close",
]
MAX_BARS = 2000


def fetch_chunk(symbol: str, resolution: str, start: int, end: int) -> list[dict]:
    query = urllib.parse.urlencode({
        "resolution": resolution, "symbol": symbol, "start": start, "end": end,
    })
    request = urllib.request.Request(
        f"{API}?{query}", headers={"Accept": "application/json", "User-Agent": "tradelikewhale"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        document = json.load(response)
    if not document.get("success", False):
        raise RuntimeError(f"Delta candle request failed: {document}")
    return document.get("result", [])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="XAUTUSD")
    parser.add_argument("--timeframe", choices=["5min", "15min"], default="15min")
    parser.add_argument("--start", required=True, help="UTC date/time, e.g. 2025-12-10")
    parser.add_argument("--end", required=True, help="UTC date/time, e.g. 2026-12-10")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    start = int(datetime.fromisoformat(args.start.replace("Z", "+00:00")).replace(tzinfo=UTC).timestamp())
    end = int(datetime.fromisoformat(args.end.replace("Z", "+00:00")).replace(tzinfo=UTC).timestamp())
    resolution = {"5min": "5m", "15min": "15m"}[args.timeframe]
    bar_seconds = {"5min": 5 * 60, "15min": 15 * 60}[args.timeframe]
    step = bar_seconds * MAX_BARS
    rows: dict[int, dict] = {}
    cursor = start
    while cursor < end:
        chunk_end = min(cursor + step, end)
        batch = fetch_chunk(args.symbol, resolution, cursor, chunk_end)
        for row in batch:
            stamp = int(row["time"])
            if start <= stamp < end:
                rows[stamp] = row
        print(f"{datetime.fromtimestamp(cursor, UTC).isoformat()} -> {len(batch)} bars", flush=True)
        cursor = chunk_end
        time.sleep(0.05)
    target = Path(args.out or f"data/{args.timeframe}_time/{args.symbol}_{args.timeframe}.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        for stamp, row in sorted(rows.items()):
            values = [row.get("open"), row.get("high"), row.get("low"), row.get("close"), row.get("volume", 0)]
            writer.writerow([
                datetime.fromtimestamp(stamp, UTC).strftime("%Y-%m-%d %H:%M:%S"),
                *values, *values[:4],
            ])
    print(f"wrote {len(rows)} bars to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
