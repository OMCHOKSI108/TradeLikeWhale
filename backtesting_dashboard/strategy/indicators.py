import numpy as np
import pandas as pd
from typing import Dict, Any


# --------------------------------------------------------------------------------------
# Technical indicators
# --------------------------------------------------------------------------------------
def compute_moving_average(series: pd.Series, period: int) -> pd.Series:
    """Simple moving average."""
    return series.rolling(period).mean()


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range."""
    tr = df["high"] - df["low"]
    return tr.rolling(period).mean()


def compute_signal(fast_ma: pd.Series, slow_ma: pd.Series, smoothing: int = 1) -> pd.Series:
    """Generate raw signal and apply smoothing."""
    signal_raw = np.where(fast_ma > slow_ma, 1, -1)
    if smoothing > 1:
        signal = pd.Series(signal_raw).rolling(smoothing).mean().apply(lambda x: 1 if x > 0 else -1)
    else:
        signal = pd.Series(signal_raw)
    return signal


def compute_signal_change(signal: pd.Series) -> pd.Series:
    """Detect when signal changes."""
    return signal.diff()
