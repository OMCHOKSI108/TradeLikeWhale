import numpy as np
import pandas as pd
from typing import Dict, Any

from .indicators import compute_moving_average, compute_atr, compute_signal, compute_signal_change


# --------------------------------------------------------------------------------------
# Signal generation logic
# --------------------------------------------------------------------------------------
def generate_ma_cross_signals(
    df: pd.DataFrame,
    fast: int = 10,
    slow: int = 30,
    atr_period: int = 14,
    smoothing: int = 1,
) -> pd.DataFrame:
    """
    Generate MA crossover signals with ATR.
    Returns DataFrame with signal columns added.
    """
    df = df.copy()
    df["ma_fast"] = compute_moving_average(df["close"], fast)
    df["ma_slow"] = compute_moving_average(df["close"], slow)
    df["signal_raw"] = compute_signal(df["ma_fast"], df["ma_slow"], smoothing)
    df["signal"] = df["signal_raw"]
    df["signal_change"] = compute_signal_change(df["signal"])
    df["atr"] = compute_atr(df, atr_period)
    return df
