"""Pull XAUUSD M15 bars from the MT5 terminal bridge (read-only).

The bridge is the same RPyC link the trading gateway uses; this module only
calls ``copy_rates_from_pos`` and never touches orders. Bars come from the
broker feed, so ``ask = bid + spread`` uses the per-bar spread MT5 reports.

Usage:
    python -m strategies.TrendlineBreakTrendVol.python.fetch_mt5 --out data/15min_time/XAUUSD_15min.csv

MT5 stamps bars in the broker's server clock. The offset is measured from the
live tick against UTC at pull time (2h on the Elefin-Demo account, fixed all
year: cross-checking the same bars against a UTC-labelled feed shows a constant
5h difference in both January and July), and the CSV is written in UTC.
"""

import argparse
import os
import time
from pathlib import Path

import pandas as pd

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
TIMEFRAMES = {
    "1min": "TIMEFRAME_M1",
    "5min": "TIMEFRAME_M5",
    "15min": "TIMEFRAME_M15",
    "1hr": "TIMEFRAME_H1",
}


def _connect():
    import rpyc
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
    host = os.getenv("MT5_BRIDGE_HOST") or "172.21.0.1"
    port = int(os.getenv("MT5_BRIDGE_PORT") or "18812")
    conn = rpyc.classic.connect(host, port)
    conn._config["sync_request_timeout"] = 120
    mt5 = conn.modules.MetaTrader5
    ok = mt5.initialize(
        login=int(os.environ["MT5_LOGIN"]),
        password=os.environ["MT5_PASSWORD"],
        server=os.environ["MT5_SERVER"],
    )
    if not ok:
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
    return mt5


def _resolve(mt5, symbol: str) -> str:
    for candidate in (symbol, f"{symbol}#", f"{symbol}m", "GOLD.i#", "GOLD"):
        info = mt5.symbol_info(candidate)
        if info is not None:
            mt5.symbol_select(candidate, True)
            return candidate
    raise ValueError(f"MT5 has no symbol matching {symbol}")


def fetch(mt5, symbol: str, timeframe: str, chunk: int, max_bars: int) -> pd.DataFrame:
    from rpyc.utils.classic import obtain

    constant = getattr(mt5, TIMEFRAMES[timeframe])
    parts, pos = [], 0
    while pos < max_bars:
        rates = obtain(mt5.copy_rates_from_pos(symbol, constant, pos, min(chunk, max_bars - pos)))
        if rates is None or len(rates) == 0:
            break
        parts.append(pd.DataFrame(rates))
        pos += len(rates)
        if len(rates) < chunk:
            break
    if not parts:
        raise RuntimeError(f"MT5 returned no {timeframe} bars for {symbol}")
    frame = pd.concat(parts, ignore_index=True)
    frame["ts"] = pd.to_datetime(frame["time"], unit="s")
    frame = frame.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    return frame


def server_offset_hours(mt5, symbol: str) -> float:
    """Measured server-clock offset from UTC, rounded to whole hours."""
    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        raise RuntimeError("No tick available to measure the server clock")
    return round((float(tick.time) - time.time()) / 3600.0)


def to_schema(frame: pd.DataFrame, point: float, utc_offset: float) -> pd.DataFrame:
    out = pd.DataFrame(
        {
            "ts": (frame["ts"] - pd.Timedelta(hours=utc_offset)).dt.strftime("%Y-%m-%d %H:%M:%S"),
            "open": frame["open"],
            "high": frame["high"],
            "low": frame["low"],
            "close": frame["close"],
            "volume": frame["tick_volume"],
        }
    )
    spread = (frame["spread"].astype(float) * point).clip(lower=0.0)
    for source, target in (
        ("open", "ask_open"),
        ("high", "ask_high"),
        ("low", "ask_low"),
        ("close", "ask_close"),
    ):
        out[target] = (frame[source] + spread).round(2)
    return out[FIELDS]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="XAUUSD")
    parser.add_argument("--timeframe", default="15min", choices=sorted(TIMEFRAMES))
    parser.add_argument("--out", default="data/15min_time/XAUUSD_15min.csv")
    parser.add_argument(
        "--utc-offset-hours",
        type=float,
        default=None,
        help="server clock minus UTC; measured from the live tick when omitted",
    )
    parser.add_argument("--chunk", type=int, default=5000)
    parser.add_argument("--max-bars", type=int, default=200_000)
    args = parser.parse_args(argv)

    mt5 = _connect()
    symbol = _resolve(mt5, args.symbol)
    info = mt5.symbol_info(symbol)
    offset = (
        args.utc_offset_hours
        if args.utc_offset_hours is not None
        else server_offset_hours(mt5, symbol)
    )
    raw = fetch(mt5, symbol, args.timeframe, args.chunk, args.max_bars)
    out = to_schema(raw, float(info.point), offset)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(target, index=False)
    spread = (out["ask_close"] - out["close"]).describe()
    print(f"{symbol} {args.timeframe} {out.ts.iloc[0]} -> {out.ts.iloc[-1]} rows={len(out)}")
    print(f"server_clock_minus_utc={offset:+.0f}h (applied); ask=bid+spread*point")
    print(f"spread mean={spread['mean']:.3f} median={spread['50%']:.3f} max={spread['max']:.3f}")
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
