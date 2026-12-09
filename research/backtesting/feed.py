"""Load the local bid/ask CSV a stored run needs.

The MT5 XAUUSD export carries real ask columns; the crypto exports are bid-only,
so their ask is rebuilt from the documented fractional spread in
``contract_specs`` and the manifest records which of the two happened. Nothing
here touches the broker.
"""

import os
from pathlib import Path

import pandas as pd

from research.backtesting.contract_specs import spec_for
from research.backtesting.trendline.data import load_frame, resolve_path
from research.backtesting.trendline.portfolio_backtest import (
    _add_synthetic_ask,
    _load_frame_raw,
)


def load_bid_ask(
    symbol: str,
    timeframe: str = "15min",
    start: str | None = None,
    end: str | None = None,
    data_dir: str | None = None,
) -> tuple[pd.DataFrame, Path]:
    """Return (frame with bid+ask columns, source path)."""
    root = data_dir if data_dir is not None else os.getenv("DATA_DIR")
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
