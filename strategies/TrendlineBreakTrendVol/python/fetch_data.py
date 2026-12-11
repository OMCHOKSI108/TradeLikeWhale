"""Download and convert free XAUUSD M15 bid/ask bars (EV Trading Labs).

Usage:
    python -m strategies.TrendlineBreakTrendVol.python.fetch_data --years 2023 2024 2025

The public endpoint currently serves 2023-2025 without authentication; later
years return HTTP 401. The output matches ``data/15min_time/XAUUSD#_15min.csv``.
"""

import argparse
import csv
import gzip
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

BASE = "https://evtradelabs.com/api/simulator/data/XAUUSD/M15/{year}.json.gz"
FIELDS = [
    "ts",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
]


def fetch(year: int, timeout: int = 120) -> list[dict]:
    request = urllib.request.Request(BASE.format(year=year), headers={"User-Agent": "research"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = gzip.decompress(response.read())
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"unexpected payload for {year}")
    return rows


def convert(rows: list[dict]) -> list[list]:
    out = []
    for row in rows:
        stamp = datetime.fromtimestamp(int(row["ts"]), tz=UTC)
        out.append(
            [
                stamp.strftime("%Y-%m-%d %H:%M:%S"),
                row["o"],
                row["h"],
                row["l"],
                row["c"],
                row.get("v", 0.0),
                row["ao"],
                row["ah"],
                row["al"],
                row["ac"],
            ]
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, nargs="+", default=[2023, 2024, 2025])
    parser.add_argument("--out", default="data/15min_time/XAUUSD#_15min.csv")
    args = parser.parse_args(argv)
    rows: list[list] = []
    for year in sorted(set(args.years)):
        batch = convert(fetch(year))
        print(f"{year}: {len(batch)} bars")
        rows.extend(batch)
    rows.sort(key=lambda item: item[0])
    unique = []
    seen = set()
    for row in rows:
        if row[0] in seen:
            continue
        seen.add(row[0])
        unique.append(row)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerows(unique)
    print(f"wrote {len(unique)} rows to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
