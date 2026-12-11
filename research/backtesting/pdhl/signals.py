"""PDH/PDL sweep detection and EMA confirmation.

Definitions, in bar order, with no look-ahead:

1. A *session* is the broker-server day (UTC+2, matching the MT5 XAUUSD clock).
   The previous day's high/low (PDH/PDL) is computed from completed sessions
   only - a bar on day D never sees day D's own extremes.
2. A **sweep** is a bar that trades through the level and closes back inside:
   - PDL sweep (long setup): ``low < PDL`` and ``close > PDL``
   - PDH sweep (short setup): ``high > PDH`` and ``close < PDH``
3. **Confirmation**: within ``confirm_bars`` after the sweep, a bar closes
   beyond the sweep bar's extreme *and* the EMA has turned:
   - long: ``close > high[sweep]`` and EMA rising over ``ema_slope_bars``
   - short: ``close < low[sweep]`` and EMA falling
4. The signal is acted on at the **next** bar's open, never on the signal bar.

The stop is the sweep window's opposite extreme padded by
``sweep_buffer_atr * ATR``; the target is ``rr`` times that risk.
"""

import numpy as np
import pandas as pd

from research.backtesting.pdhl.params import PdhParams
from strategies.TrendlineBreakTrendVol.python import indicators as ta

SERVER_OFFSET = pd.Timedelta(hours=2)


def day_levels(frame: pd.DataFrame, lookback: int = 1) -> tuple[pd.Series, pd.Series]:
    """Previous-session high/low, aligned back onto every bar."""
    stamps = pd.to_datetime(frame["ts"], utc=True)
    session = (stamps + SERVER_OFFSET).dt.normalize()
    highs = frame.groupby(session)["high"].max()
    lows = frame.groupby(session)["low"].min()
    pdh = session.map(highs.shift(lookback))
    pdl = session.map(lows.shift(lookback))
    return pdh.astype(float), pdl.astype(float)


def prepare(frame: pd.DataFrame, params: PdhParams) -> pd.DataFrame:
    data = frame.copy().reset_index(drop=True)
    data["pdh"], data["pdl"] = day_levels(data, params.pdh_lookback_days)

    close = data["close"].to_numpy(dtype=float)
    high = data["high"].to_numpy(dtype=float)
    low = data["low"].to_numpy(dtype=float)
    ema = ta.ema(close, params.ema_period)
    atr = ta.wilder_atr(high, low, close, params.sl_atr_period)

    k = params.ema_slope_bars
    rising: np.ndarray = np.zeros(len(close), dtype=bool)
    falling: np.ndarray = np.zeros(len(close), dtype=bool)
    rising[k:] = ema[k:] > ema[:-k]
    falling[k:] = ema[k:] < ema[:-k]

    pdh = data["pdh"].to_numpy(dtype=float)
    pdl = data["pdl"].to_numpy(dtype=float)
    long_sweep = np.isfinite(pdl) & (low < pdl) & (close > pdl)
    short_sweep = np.isfinite(pdh) & (high > pdh) & (close < pdh)

    n = len(close)
    side: np.ndarray = np.zeros(n, dtype=np.int8)
    stop: np.ndarray = np.full(n, np.nan)
    warmup = max(params.ema_period, params.sl_atr_period)
    counts = {"pdl_sweeps": 0, "pdh_sweeps": 0, "confirmed": 0, "expired": 0}
    pending: dict | None = None

    for i in range(n):
        confirmed_now = False
        if pending is not None:
            if i > pending["expiry"]:
                counts["expired"] += 1
                pending = None
            else:
                s = pending["index"]
                if pending["side"] > 0:
                    hit = close[i] > high[s] and rising[i]
                else:
                    hit = close[i] < low[s] and falling[i]
                if hit and i > s and i >= warmup:
                    window = slice(s, i + 1)
                    buffer = params.sweep_buffer_atr * atr[i] if np.isfinite(atr[i]) else 0.0
                    if pending["side"] > 0:
                        extreme = float(low[window].min())
                        stop[i] = extreme - buffer
                    else:
                        extreme = float(high[window].max())
                        stop[i] = extreme + buffer
                    side[i] = pending["side"]
                    counts["confirmed"] += 1
                    confirmed_now = True
                    pending = None
                elif hit:
                    # Confirmation on the warm-up bars is ignored, not deferred:
                    # the setup was already too early to trade.
                    counts["expired"] += 1
                    pending = None

        if pending is None and not confirmed_now and i < n - 1 and long_sweep[i]:
            pending = {
                "side": 1,
                "index": i,
                "expiry": min(i + params.confirm_bars, n - 1),
            }
            counts["pdl_sweeps"] += 1
        elif pending is None and not confirmed_now and i < n - 1 and short_sweep[i]:
            pending = {
                "side": -1,
                "index": i,
                "expiry": min(i + params.confirm_bars, n - 1),
            }
            counts["pdh_sweeps"] += 1

    data["ema"] = ema
    data["atr"] = atr
    data["signal_side"] = side
    data["signal_stop"] = stop
    data["warmup"] = np.arange(n) < warmup
    data.attrs["signal_counts"] = counts
    return data
