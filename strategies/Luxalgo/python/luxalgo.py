"""Closed-candle Python port of LuxAlgo Trendlines with Breaks (Pine Script v5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True, slots=True)
class LuxalgoParams:
    """Pine inputs that affect the non-repainting breakout state."""

    length: int = 14
    mult: float = 1.0
    slope_method: str = "atr"
    backpaint: bool = True
    has_forming_bar: bool = True

    def __post_init__(self) -> None:
        if self.length < 2:
            raise ValueError("length must be at least 2")
        if self.mult < 0:
            raise ValueError("mult must be non-negative")
        if self.slope_method not in {"atr", "stdev", "linreg"}:
            raise ValueError("slope_method must be atr, stdev or linreg")


def wilder_atr(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    length: int,
) -> np.ndarray:
    """Compute Pine Script compatible ta.atr(length) using Wilder's RMA."""
    n = len(close)
    tr: np.ndarray = np.empty(n, dtype=float)
    tr[0] = high[0] - low[0]
    if n > 1:
        prev_close = close[:-1]
        tr[1:] = np.maximum(
            high[1:] - low[1:],
            np.maximum(np.abs(high[1:] - prev_close), np.abs(low[1:] - prev_close)),
        )

    atr: np.ndarray = np.full(n, np.nan, dtype=float)
    if n < length:
        return atr

    # Pine ta.rma seeds with SMA of the first `length` values, then alpha = 1 / length
    atr[length - 1] = np.mean(tr[:length])
    alpha = 1.0 / length
    for i in range(length, n):
        atr[i] = alpha * tr[i] + (1.0 - alpha) * atr[i - 1]
    return atr


def slope_series(
    close: np.ndarray,
    atr: np.ndarray,
    length: int,
    mult: float,
    slope_method: str,
) -> np.ndarray:
    """Compute per-bar slope matching Pine Script's Atr, Stdev, or Linreg options."""
    n = len(close)
    slope: np.ndarray = np.zeros(n, dtype=float)

    if slope_method == "atr":
        valid = ~np.isnan(atr)
        slope[valid] = (atr[valid] / length) * mult
        return slope

    if slope_method == "stdev":
        # Pine ta.stdev uses population standard deviation (ddof=0)
        s = pd.Series(close).rolling(window=length, min_periods=length).std(ddof=0).to_numpy()
        valid = ~np.isnan(s)
        slope[valid] = (s[valid] / length) * mult
        return slope

    if slope_method == "linreg":
        # Pine formula:
        # abs(sma(src * n, length) - sma(src, length) * sma(n, length)) / variance(n, length) / 2 * mult
        # Since bar_index n increments by 1 each bar, variance(n, length) is constant: (length^2 - 1) / 12
        var_n = (length * length - 1.0) / 12.0
        if var_n == 0.0 or n < length:
            return slope

        idx: np.ndarray = np.arange(n, dtype=float)
        sma_src_n = pd.Series(close * idx).rolling(length, min_periods=length).mean().to_numpy()
        sma_src = pd.Series(close).rolling(length, min_periods=length).mean().to_numpy()
        sma_n = pd.Series(idx).rolling(length, min_periods=length).mean().to_numpy()

        valid = ~np.isnan(sma_src)
        cov = np.abs(sma_src_n[valid] - sma_src[valid] * sma_n[valid])
        slope[valid] = (cov / var_n / 2.0) * mult
        return slope

    raise ValueError(f"Unsupported slope_method: {slope_method}")


def _pine_pivots(high: np.ndarray, low: np.ndarray, length: int) -> tuple[np.ndarray, np.ndarray]:
    """Detect confirmed ta.pivothigh(length, length) and ta.pivotlow(length, length).

    At confirmation index `i`, checks candidate pivot at `p = i - length` against window
    `[i - 2*length, i]`. Matches Pine Script's rightmost tie-breaking behavior.
    """
    n = len(high)
    ph: np.ndarray = np.full(n, np.nan, dtype=float)
    pl: np.ndarray = np.full(n, np.nan, dtype=float)

    for i in range(2 * length, n):
        p = i - length
        win_start = i - 2 * length
        win_end = i + 1

        h_win = high[win_start:win_end]
        cand_h = high[p]
        # Candidate must be >= all bars in window, and strictly > bars strictly to its right
        if cand_h == np.max(h_win) and np.all(cand_h > high[p + 1 : win_end]):
            ph[i] = cand_h

        l_win = low[win_start:win_end]
        cand_l = low[p]
        # Candidate must be <= all bars in window, and strictly < bars strictly to its right
        if cand_l == np.min(l_win) and np.all(cand_l < low[p + 1 : win_end]):
            pl[i] = cand_l

    return ph, pl


def trendline_state(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    slope: np.ndarray,
    length: int,
    replay_bars: int | None = None,
    confirm: Any = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Replicate LuxAlgo trendline projection and breakout state transitions."""
    n = len(close)
    ph, pl = _pine_pivots(high, low, length)

    upper = 0.0
    lower = 0.0
    slope_ph = 0.0
    slope_pl = 0.0
    upos = 0
    dnos = 0

    upper_break: np.ndarray = np.zeros(n, dtype=bool)
    lower_break: np.ndarray = np.zeros(n, dtype=bool)
    upper_line: np.ndarray = np.full(n, np.nan, dtype=float)
    lower_line: np.ndarray = np.full(n, np.nan, dtype=float)

    start_idx = max(0, n - replay_bars) if replay_bars is not None else 0

    for i in range(start_idx, n):
        has_ph = not np.isnan(ph[i])
        has_pl = not np.isnan(pl[i])

        if has_ph:
            slope_ph = float(slope[i])
            upper = float(ph[i])
        else:
            upper = upper - slope_ph

        if has_pl:
            slope_pl = float(slope[i])
            lower = float(pl[i])
        else:
            lower = lower + slope_pl

        rt_upper = upper - slope_ph * length
        rt_lower = lower + slope_pl * length
        upper_line[i] = rt_upper
        lower_line[i] = rt_lower

        prev_upos = upos
        prev_dnos = dnos

        if has_ph:
            upos = 0
        elif close[i] > rt_upper:
            upos = 1

        if has_pl:
            dnos = 0
        elif close[i] < rt_lower:
            dnos = 1

        upper_break[i] = upos > prev_upos
        lower_break[i] = dnos > prev_dnos

    return upper_break, lower_break, upper_line, lower_line


def _timestamp_series(values: pd.Series) -> pd.Series:
    """Parse datetime, second-epoch, or millisecond-epoch timestamps cleanly to UTC."""
    if pd.api.types.is_datetime64_any_dtype(values):
        return pd.to_datetime(values, utc=True)

    numeric = pd.to_numeric(values, errors="coerce")
    if numeric.notna().all():
        # Values > 1e11 represent milliseconds (post-1973 in ms, vs year 5138 in seconds)
        unit = "ms" if numeric.abs().max() > 1e11 else "s"
        return pd.to_datetime(numeric, unit=unit, utc=True)

    return pd.to_datetime(values, utc=True)


def _normalise_bars(bars: Any) -> pd.DataFrame:
    """Validate required OHLC columns, normalize timestamps, and sort chronologically."""
    frame = bars.copy() if isinstance(bars, pd.DataFrame) else pd.DataFrame(bars)
    required = {"high", "low", "close"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Luxalgo candles are missing required columns: {sorted(missing)}")

    if "ts" not in frame.columns:
        if "time" in frame.columns:
            frame["ts"] = _timestamp_series(frame["time"])
        else:
            frame["ts"] = pd.to_datetime(frame.index, utc=True)
    else:
        frame["ts"] = _timestamp_series(frame["ts"])

    frame = (
        frame.sort_values("ts").drop_duplicates(subset=["ts"], keep="last").reset_index(drop=True)
    )
    return frame


class LuxalgoStrategy:
    """Evaluate LuxAlgo's confirmed upper/lower trendline break transitions."""

    def __init__(self, hyperparameters: dict[str, Any] | None = None) -> None:
        values = hyperparameters or {}
        self.params = LuxalgoParams(
            length=int(values.get("length", 14)),
            mult=float(values.get("mult", 1.0)),
            slope_method=str(values.get("slope_method", "atr")).lower(),
            backpaint=bool(values.get("backpaint", True)),
            has_forming_bar=bool(values.get("has_forming_bar", True)),
        )

    def prepare(self, bars: Any) -> pd.DataFrame:
        """Prepare the causal Pine series for the canonical backtest engine."""
        frame = _normalise_bars(bars)
        high = frame["high"].to_numpy(dtype=float)
        low = frame["low"].to_numpy(dtype=float)
        close = frame["close"].to_numpy(dtype=float)
        atr = wilder_atr(high, low, close, self.params.length)
        slope = slope_series(
            close,
            atr,
            self.params.length,
            self.params.mult,
            self.params.slope_method,
        )
        upper_break, lower_break, upper_line, lower_line = trendline_state(
            high,
            low,
            close,
            slope,
            self.params.length,
        )
        frame["atr"] = atr
        frame["luxalgo_signal_atr"] = atr
        frame["luxalgo_slope"] = slope
        frame["luxalgo_upper"] = upper_line
        frame["luxalgo_lower"] = lower_line
        frame["luxalgo_upper_break"] = upper_break
        frame["luxalgo_lower_break"] = lower_break
        return frame

    def signal(self, row: pd.Series) -> tuple[str, dict[str, Any]]:
        """Return the Pine alert transition already prepared for this candle."""
        upper_break = bool(row.get("luxalgo_upper_break", False))
        lower_break = bool(row.get("luxalgo_lower_break", False))
        if upper_break and lower_break:
            return "HOLD", {"signal": "CONFLICT_BREAK"}
        if upper_break:
            return "BUY", {"signal": "UPPER_BREAK"}
        if lower_break:
            return "SELL", {"signal": "LOWER_BREAK"}
        return "HOLD", {}

    def decide(self, bars: Any) -> dict[str, Any]:
        """Return a BUY/SELL transition from the last fully closed candle."""
        frame = _normalise_bars(bars)
        min_bars = 2 * self.params.length + (2 if self.params.has_forming_bar else 1)
        if len(frame) < min_bars:
            return {"action": "HOLD"}

        high = frame["high"].to_numpy(dtype=float)
        low = frame["low"].to_numpy(dtype=float)
        close = frame["close"].to_numpy(dtype=float)

        atr = wilder_atr(high, low, close, self.params.length)
        slope = slope_series(
            close,
            atr,
            self.params.length,
            self.params.mult,
            self.params.slope_method,
        )
        upper_break, lower_break, upper_line, lower_line = trendline_state(
            high,
            low,
            close,
            slope,
            self.params.length,
        )

        closed_index = len(frame) - 2 if self.params.has_forming_bar else len(frame) - 1
        bar_time = int(pd.Timestamp(frame.iloc[closed_index]["ts"]).timestamp())
        is_up = bool(upper_break[closed_index])
        is_dn = bool(lower_break[closed_index])

        base_payload = {
            "bar_time": bar_time,
            "upper_trendline": float(upper_line[closed_index]),
            "lower_trendline": float(lower_line[closed_index]),
        }

        if is_up and is_dn:
            return {"action": "HOLD", "signal": "CONFLICT_BREAK", **base_payload}
        if is_up:
            return {"action": "BUY", "signal": "UPPER_BREAK", **base_payload}
        if is_dn:
            return {"action": "SELL", "signal": "LOWER_BREAK", **base_payload}
        return {"action": "HOLD", **base_payload}


Strategy = LuxalgoStrategy

__all__ = [
    "LuxalgoParams",
    "LuxalgoStrategy",
    "Strategy",
    "wilder_atr",
    "slope_series",
    "trendline_state",
]
