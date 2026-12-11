"""Data loading and bid-to-ask normalization for the legacy portfolio run."""

from __future__ import annotations

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.data import resolve_path
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.presets import build as build_preset
from strategies.TrendlineBreakTrendVol.python.specs import SYMBOL_SPECS

BID = ("open", "high", "low", "close", "volume")


def add_synthetic_ask(frame: pd.DataFrame, spread_pct: float) -> pd.DataFrame:
    """Add ask columns from bid bars plus a fixed fractional spread."""
    spread = frame["close"] * spread_pct / 100.0
    result = frame.copy()
    result["ask_open"] = result["open"] + spread
    result["ask_high"] = result["high"] + spread
    result["ask_low"] = result["low"] + spread
    result["ask_close"] = result["close"] + spread
    return result


def load_frame_raw(
    symbol: str,
    timeframe: str,
    start: str | None,
    end: str | None,
    data_dir: str | None,
) -> pd.DataFrame:
    disk_symbol = symbol + ("#" if not symbol.endswith("#") and symbol != "XAUUSD" else "")
    path = resolve_path(disk_symbol, timeframe, data_dir)
    frame = pd.read_csv(path)
    frame.columns = [column.strip().lower() for column in frame.columns]
    time_col = next((column for column in ("ts", "timestamp", "gmt time", "time") if column in frame), None)
    if time_col is None:
        raise ValueError(f"{path} has no timestamp column")
    frame["ts"] = pd.to_datetime(frame[time_col], utc=True, format="mixed")
    frame = frame.dropna(subset=["ts"]).sort_values("ts")
    frame = frame.drop_duplicates("ts", keep="last").reset_index(drop=True)
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] < pd.Timestamp(end, tz="UTC")]
    for column in BID:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=list(BID)).reset_index(drop=True)
    if frame.empty:
        raise ValueError(f"No rows left for {symbol} after filtering")
    return frame


def load_symbol(
    symbol: str,
    start: str | None,
    end: str | None,
    data_dir: str | None,
) -> tuple[pd.DataFrame, TrendlineParams]:
    """Return a frame with ask prices and the trend-vol preset parameters."""
    spec = SYMBOL_SPECS[symbol]
    frame = load_frame_raw(symbol, "15min", start, end, data_dir)
    spread_pct = spec["synthetic_spread_pct"]
    ask_missing = "ask_open" not in frame.columns or frame["ask_open"].isna().all()
    if ask_missing or spread_pct > 0:
        frame = add_synthetic_ask(frame, spread_pct)
    params = build_preset(
        "trend_vol",
        symbol=symbol,
        contract_size=spec["contract_size"],
        point=spec["point"],
        lot_min=spec["lot_min"],
        lot_step=spec["lot_step"],
        lot_max=spec["lot_max"],
        leverage=spec["leverage"],
    )
    return frame, params
