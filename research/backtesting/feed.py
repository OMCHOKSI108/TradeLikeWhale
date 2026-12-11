"""Load the local bid/ask CSV a stored run needs.

The MT5 XAUUSD export carries real ask columns; the crypto exports are bid-only,
so their ask is rebuilt from the documented fractional spread in
``contract_specs`` and the manifest records which of the two happened. Nothing
here touches the broker.

Only M15 files are shipped. Higher traded timeframes are built by aggregating
that feed on UTC clock boundaries (``30min``, ``1h``, ``4h``), which keeps OHLC
and the bid/ask spread consistent bar by bar.
"""

import os
from pathlib import Path

import pandas as pd

from research.backtesting.contract_specs import spec_for
from strategies.TrendlineBreakTrendVol.python.data import load_frame, resolve_path
from strategies.TrendlineBreakTrendVol.python.portfolio_backtest import (
    _add_synthetic_ask,
    _load_frame_raw,
)

BASE_TIMEFRAME = "15min"

# Traded timeframe -> pandas rule. Buckets start at midnight UTC because the
# epoch is midnight-aligned; label/closed both on the left edge.
RESAMPLE_RULES = {
    "30min": "30min",
    "1h": "60min",
    "1hr": "60min",
    "2h": "120min",
    "4h": "240min",
    "4hr": "240min",
}

BID_COLUMNS = ["open", "high", "low", "close"]
ASK_COLUMNS = ["ask_open", "ask_high", "ask_low", "ask_close"]


def _slice(frame: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    if start:
        frame = frame[frame["ts"] >= pd.Timestamp(start, tz="UTC")]
    if end:
        frame = frame[frame["ts"] < pd.Timestamp(end, tz="UTC")]
    return frame.sort_values("ts").reset_index(drop=True)


def resample_bid_ask(frame: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Aggregate bid and ask OHLC to a higher clock timeframe."""
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "ask_open": "first",
        "ask_high": "max",
        "ask_low": "min",
        "ask_close": "last",
    }
    if "volume" in frame.columns:
        agg["volume"] = "sum"
    out = (
        frame.set_index("ts")
        .resample(rule, label="left", closed="left", origin="epoch")
        .agg(agg)
        .dropna(subset=BID_COLUMNS + ASK_COLUMNS)
        .reset_index()
    )
    out["ts"] = pd.to_datetime(out["ts"], utc=True)
    return out


def _load_exact(
    symbol: str,
    timeframe: str,
    start: str | None,
    end: str | None,
    root: str | None,
) -> tuple[pd.DataFrame, Path]:
    spec = spec_for(symbol)
    try:
        frame, path = load_frame(symbol, timeframe, start=start, end=end, data_dir=root)
    except ValueError:
        # Bid-only feed: load the bid columns, then add the synthetic ask.
        frame = _load_frame_raw(symbol, timeframe, start, end, root)
        disk = symbol if symbol.endswith("#") or symbol == "XAUUSD" else f"{symbol}#"
        path = resolve_path(disk, timeframe, root)
        if not spec["synthetic_spread_pct"]:
            raise
        frame = _add_synthetic_ask(frame, spec["synthetic_spread_pct"])
    else:
        if spec["synthetic_spread_pct"] > 0:
            frame = _add_synthetic_ask(frame, spec["synthetic_spread_pct"])
    return frame, path


def load_bid_ask(
    symbol: str,
    timeframe: str = BASE_TIMEFRAME,
    start: str | None = None,
    end: str | None = None,
    data_dir: str | None = None,
) -> tuple[pd.DataFrame, Path]:
    """Return (frame with bid+ask columns, source path).

    ``timeframe`` may be a shipped file (``15min``) or a clock multiple of it
    (``30min``, ``1h``, ``2h``, ``4h``); the latter is resampled on demand.
    """
    root = data_dir if data_dir is not None else os.getenv("DATA_DIR")
    rule = RESAMPLE_RULES.get(timeframe)
    try:
        return _load_exact(symbol, timeframe, start, end, root)
    except FileNotFoundError:
        if rule is None:
            raise
    frame, path = _load_exact(symbol, BASE_TIMEFRAME, None, None, root)
    return _slice(resample_bid_ask(frame, rule), start, end), path


__all__ = ["BASE_TIMEFRAME", "RESAMPLE_RULES", "load_bid_ask", "resample_bid_ask"]
