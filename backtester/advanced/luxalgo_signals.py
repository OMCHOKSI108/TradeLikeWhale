"""Signal preparation and Decider adapters for Advanced backtests."""

from __future__ import annotations

import math

import pandas as pd

from backtester.advanced.models import LuxAlgoAdvancedConfig
from backtester.simple.decision import Decision
from strategies.TrendlineBreakTrendVol.python import indicators


def prepare_luxalgo(frame: pd.DataFrame, config: LuxAlgoAdvancedConfig) -> pd.DataFrame:
    """Replay the Pine state without backpainting or additional filters.

    The source indicator's ``backpaint`` option only changes drawing offsets;
    it does not change ``upos``/``dnos`` alert transitions. The backtester uses
    those transitions on closed candles and never uses the drawing offset.
    """
    out = frame.copy().reset_index(drop=True)
    if "ts" not in out.columns:
        if "time_utc" not in out.columns:
            raise ValueError("LuxAlgo data requires ts or time_utc")
        out["ts"] = pd.to_datetime(out["time_utc"], utc=True)
    else:
        out["ts"] = pd.to_datetime(out["ts"], utc=True)
    high = out["high"].to_numpy(dtype=float)
    low = out["low"].to_numpy(dtype=float)
    close = out["close"].to_numpy(dtype=float)
    signal_atr = indicators.wilder_atr(high, low, close, config.length)
    stop_atr = indicators.wilder_atr(high, low, close, config.stop_atr_period)
    slope = indicators.slope_series(
        close,
        signal_atr,
        config.length,
        config.mult,
        config.calc_method.lower(),
    )
    buy, sell, upper, lower = indicators.trendline_state(
        high,
        low,
        close,
        slope,
        config.length,
        replay_bars=None,
        confirm=None,
    )
    out["luxalgo_signal_atr"] = signal_atr
    out["luxalgo_atr"] = stop_atr
    out["luxalgo_slope"] = slope
    out["luxalgo_upper"] = upper
    out["luxalgo_lower"] = lower
    out["breakout_buy"] = buy
    out["breakout_sell"] = sell
    out["signal_buy"] = buy
    out["signal_sell"] = sell
    return out


class LuxAlgoAdvancedDecider:
    """Decider adapter preserving explicit LuxAlgoAdvancedConfig signal rules."""

    strategy_id = "Luxalgo"

    def __init__(self, config: LuxAlgoAdvancedConfig) -> None:
        self.config = config

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return prepare_luxalgo(frame, self.config)

    def at(self, prepared: pd.DataFrame, index: int) -> Decision:
        row = prepared.iloc[index]
        atr = float(row.get("luxalgo_atr", 0.0) or 0.0)
        if not math.isfinite(atr) or atr <= 0:
            return Decision("HOLD")
        buy = bool(row.get("signal_buy", False))
        sell = bool(row.get("signal_sell", False))
        if buy and sell:
            return Decision("HOLD", atr)
        if buy:
            side = "BUY"
        elif sell:
            side = "SELL"
        else:
            return Decision("HOLD", atr)
        sl = self.config.stop_atr_mult * atr
        tp = self.config.risk_reward * sl
        return Decision(side, atr, sl, tp)


__all__ = ["LuxAlgoAdvancedDecider", "prepare_luxalgo"]
