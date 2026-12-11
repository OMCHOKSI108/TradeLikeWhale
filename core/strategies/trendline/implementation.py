"""Live adapter for the LuxAlgo trendline-break strategy.

This deliberately reuses the authoritative research engine
(``research.backtesting.trendline``) instead of reimplementing it, so a live
signal cannot drift away from the backtest that justified it. Only the last
*closed* bar is ever read: the final row is the bar currently forming.
"""

import math
from dataclasses import fields

import pandas as pd

from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.signals import prepare

_ENGINE_FIELDS = {field.name for field in fields(TrendlineParams)}


def params_from(hyperparameters: dict) -> TrendlineParams:
    """Map a stored strategy document onto validated engine parameters.

    Older documents name a preset and only override a few knobs, so the preset
    is expanded first instead of falling back to dataclass defaults.
    """
    hyperparameters = hyperparameters or {}
    known = {
        key: value for key, value in hyperparameters.items() if key in _ENGINE_FIELDS
    }
    if "no_trade_weekdays" in known:
        known["no_trade_weekdays"] = tuple(int(day) for day in known["no_trade_weekdays"])
    preset = hyperparameters.get("preset")
    if preset:
        from research.backtesting.trendline.presets import build

        return build(str(preset), **known)
    return TrendlineParams(**known)


def _engine_frame(bars) -> pd.DataFrame:
    """Normalise gateway candle rows into the research engine's schema."""
    frame = bars.copy() if isinstance(bars, pd.DataFrame) else pd.DataFrame(bars)
    if "ts" not in frame.columns and "time" in frame.columns:
        values = frame["time"]
        if pd.api.types.is_datetime64_any_dtype(values):
            frame["ts"] = pd.to_datetime(values, utc=True)
        else:
            frame["ts"] = pd.to_datetime(values, unit="s", utc=True)
    if "volume" not in frame.columns and "tick_volume" in frame.columns:
        frame["volume"] = frame["tick_volume"]
    return frame


class TrendlineStrategy:
    """Closed-bar breakout signals with ATR stop and R-multiple target."""

    def __init__(self, hyperparameters: dict | None = None) -> None:
        self.params = params_from(hyperparameters or {})

    def decide(self, bars) -> dict:
        frame = _engine_frame(bars)
        prepared = prepare(frame, self.params)
        return self.decide_prepared(prepared)

    def decide_prepared(self, prepared: pd.DataFrame, index: int = -2) -> dict:
        """Evaluate one closed bar from a frame prepared once by the caller."""
        result = {"action": "HOLD", "params": self.params, "atr": 0.0}
        # The engine needs enough history for the 2*length swing window, the
        # HTF EMA and the ADX warm-up.
        if len(prepared) < 200:
            return result

        bar = prepared.iloc[index]  # last closed bar by default
        atr = float(bar["atr_sl"])
        if not math.isfinite(atr) or atr <= 0:
            return result
        result["atr"] = atr

        if bool(bar.get("warmup", False)):
            return result
        if pd.Timestamp(bar["ts"]).weekday() in self.params.no_trade_weekdays:
            return result

        if bool(bar["signal_buy"]):
            action = "BUY"
        elif bool(bar["signal_sell"]):
            action = "SELL"
        else:
            return result

        sl_distance = self.params.sl_atr_mult * atr
        result.update(
            {
                "action": action,
                "sl_distance": sl_distance,
                "tp_distance": self.params.rr * sl_distance,
                "bar_time": int(pd.Timestamp(bar["ts"]).timestamp()),
            }
        )
        return result
