"""Causal indicator ports used by the LuxAlgo trendline breakout EA."""

import numpy as np
import pandas as pd


def wilder_atr(high, low, close, period: int) -> np.ndarray:
    """Wilder RMA ATR, matching Pine ``ta.atr``."""
    hi, lo, cl = (np.asarray(x, dtype=float) for x in (high, low, close))
    n = len(hi)
    out = np.full(n, np.nan)
    if n == 0 or period < 1:
        return out
    tr = np.empty(n)
    tr[0] = hi[0] - lo[0]
    for i in range(1, n):
        tr[i] = max(hi[i] - lo[i], abs(hi[i] - cl[i - 1]), abs(lo[i] - cl[i - 1]))
    if n >= period:
        out[period - 1] = tr[:period].mean()
        for i in range(period, n):
            out[i] = (out[i - 1] * (period - 1) + tr[i]) / period
    return out


def _rma(values: np.ndarray, period: int) -> np.ndarray:
    n = len(values)
    out = np.full(n, np.nan)
    if n < period or period < 1:
        return out
    out[period - 1] = values[:period].mean()
    for i in range(period, n):
        out[i] = (out[i - 1] * (period - 1) + values[i]) / period
    return out


def wilder_adx(high, low, close, period: int = 14):
    """Return (ADX, +DI, -DI) with Wilder smoothing."""
    hi, lo, cl = (np.asarray(x, dtype=float) for x in (high, low, close))
    n = len(hi)
    adx = np.full(n, np.nan)
    pdi = np.full(n, np.nan)
    mdi = np.full(n, np.nan)
    if n < 2 or period < 1:
        return adx, pdi, mdi
    tr = np.empty(n)
    plus = np.zeros(n)
    minus = np.zeros(n)
    tr[0] = hi[0] - lo[0]
    for i in range(1, n):
        up = hi[i] - hi[i - 1]
        down = lo[i - 1] - lo[i]
        plus[i] = up if up > down and up > 0 else 0.0
        minus[i] = down if down > up and down > 0 else 0.0
        tr[i] = max(hi[i] - lo[i], abs(hi[i] - cl[i - 1]), abs(lo[i] - cl[i - 1]))
    smooth_tr = _rma(tr, period)
    smooth_plus = _rma(plus, period)
    smooth_minus = _rma(minus, period)
    dx = np.full(n, np.nan)
    for i in range(period - 1, n):
        if smooth_tr[i] > 0:
            pdi[i] = 100.0 * smooth_plus[i] / smooth_tr[i]
            mdi[i] = 100.0 * smooth_minus[i] / smooth_tr[i]
            total = pdi[i] + mdi[i]
            if total > 0:
                dx[i] = 100.0 * abs(pdi[i] - mdi[i]) / total
    first = 2 * period - 2
    if n > first:
        adx[first] = np.nanmean(dx[period - 1 : first + 1])
        for i in range(first + 1, n):
            if np.isfinite(dx[i]) and np.isfinite(adx[i - 1]):
                adx[i] = (adx[i - 1] * (period - 1) + dx[i]) / period
    return adx, pdi, mdi


def ema(values, period: int) -> np.ndarray:
    return pd.Series(values, dtype=float).ewm(span=period, adjust=False).mean().to_numpy()


def slope_series(close, atr, length: int, multiplier: float, method: str) -> np.ndarray:
    """Replicate the EA's ATR / population-stdev / linreg slope formulas."""
    c = np.asarray(close, dtype=float)
    a = np.asarray(atr, dtype=float)
    n = len(c)
    out = np.full(n, np.nan)
    if method == "atr":
        for i in range(length - 1, n):
            if np.isfinite(a[i]):
                out[i] = a[i] / length * multiplier
        return out
    variance = (length * length - 1.0) / 12.0
    for i in range(length - 1, n):
        window = c[i - length + 1 : i + 1]
        if method == "stdev":
            out[i] = float(np.std(window, ddof=0)) / length * multiplier
        else:
            k: np.ndarray = np.arange(i - length + 1, i + 1, dtype=float)
            cov = float((window * k).sum() / length - window.mean() * k.mean())
            out[i] = abs(cov) / variance / 2.0 * multiplier
    return out


def pivot_flags(high, low, length: int):
    """Pivot high/low flags confirmed ``length`` bars after the candidate."""
    hi = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    n = len(hi)
    is_high: np.ndarray = np.zeros(n, dtype=bool)
    is_low: np.ndarray = np.zeros(n, dtype=bool)
    for i in range(2 * length, n):
        p = i - length
        window_h = hi[p - length : i + 1]
        window_l = lo[p - length : i + 1]
        is_high[i] = bool(np.all(window_h <= hi[p]))
        is_low[i] = bool(np.all(window_l >= lo[p]))
    return is_high, is_low


def trendline_state(
    high,
    low,
    close,
    slope,
    length: int,
    replay_bars: int | None = None,
    confirm=None,
):
    """Replay the Pine trendline state and return breakout transitions.

    When ``replay_bars`` is set, pivots older than that rolling window are
    ignored, mirroring the EA's ``InpReplayBars`` rebuild on every bar.
    ``confirm`` adds a per-bar price buffer the close must clear, which turns a
    touch into a confirmed break; ``None`` reproduces the original EA rule.
    """
    hi, lo, cl = (np.asarray(x, dtype=float) for x in (high, low, close))
    s = np.asarray(slope, dtype=float)
    cf = np.zeros(len(cl)) if confirm is None else np.asarray(confirm, dtype=float)
    n = len(cl)
    buy: np.ndarray = np.zeros(n, dtype=bool)
    sell: np.ndarray = np.zeros(n, dtype=bool)
    last_ph = np.zeros(n)
    last_pl = np.zeros(n)
    is_high, is_low = pivot_flags(hi, lo, length)
    cur_upper = cur_lower = 0.0
    slope_ph = slope_pl = 0.0
    have_ph = have_pl = False
    upos = dnos = 0
    ph = pl = 0.0
    ph_bar = pl_bar = -(10**12)
    for i in range(n):
        prev_up, prev_down = upos, dnos
        if not np.isfinite(s[i]):
            last_ph[i], last_pl[i] = ph, pl
            continue
        p = i - length
        if is_high[i]:
            slope_ph = s[i]
            cur_upper = hi[p]
            upos = 0
            have_ph = True
            ph = cur_upper
            ph_bar = i
        if is_low[i]:
            slope_pl = s[i]
            cur_lower = lo[p]
            dnos = 0
            have_pl = True
            pl = cur_lower
            pl_bar = i
        if replay_bars is not None:
            if i - ph_bar >= replay_bars:
                have_ph, upos = False, 0
            if i - pl_bar >= replay_bars:
                have_pl, dnos = False, 0
        if have_ph and not is_high[i]:
            if i - ph_bar != 0:
                cur_upper -= slope_ph
        if have_pl and not is_low[i]:
            if i - pl_bar != 0:
                cur_lower += slope_pl
        if have_ph and not is_high[i] and cl[i] > cur_upper - slope_ph * length + cf[i]:
            upos = 1
        if have_pl and not is_low[i] and cl[i] < cur_lower + slope_pl * length - cf[i]:
            dnos = 1
        buy[i] = upos == 1 and prev_up == 0
        sell[i] = dnos == 1 and prev_down == 0
        last_ph[i] = ph if have_ph else 0.0
        last_pl[i] = pl if have_pl else 0.0
    return buy, sell, last_ph, last_pl
