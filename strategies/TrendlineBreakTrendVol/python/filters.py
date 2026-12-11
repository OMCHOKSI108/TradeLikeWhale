"""Higher-timeframe trend filter used by the EA."""

import numpy as np
import pandas as pd


def htf_trend(ts, close, minutes: int, period: int, slope_bars: int):
    """Causal higher-timeframe EMA filter; uses only closed HTF bars.

    Returns ``(bullish, bearish)`` boolean arrays aligned to the input bars,
    matching the EA's ``EmaTrendOK`` for the HTF branch.
    """
    index = pd.DatetimeIndex(pd.to_datetime(ts, utc=True))
    series = pd.Series(np.asarray(close, dtype=float), index=index)
    htf = series.resample(f"{minutes}min", label="left", closed="left").last().dropna()
    bullish: np.ndarray = np.zeros(len(index), dtype=bool)
    bearish: np.ndarray = np.zeros(len(index), dtype=bool)
    if len(htf) <= slope_bars:
        return bullish, bearish
    htf_ema = htf.ewm(span=period, adjust=False).mean()
    close_times = (htf.index + pd.Timedelta(minutes=minutes)).to_numpy()
    raw = np.asarray(np.searchsorted(close_times, index.to_numpy(), side="right"))
    positions = [int(p) - 1 for p in raw.tolist()]
    values = htf.to_numpy()
    averages = htf_ema.to_numpy()
    for j, k in enumerate(positions):
        if k < slope_bars:
            continue
        rising = averages[k] > averages[k - slope_bars]
        falling = averages[k] < averages[k - slope_bars]
        bullish[j] = values[k] > averages[k] and rising
        bearish[j] = values[k] < averages[k] and falling
    return bullish, bearish
