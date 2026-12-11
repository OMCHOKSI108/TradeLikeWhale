"""Indicator preparation and closed-bar signal generation."""

import numpy as np
import pandas as pd

from strategies.TrendlineBreakTrendVol.python import filters
from strategies.TrendlineBreakTrendVol.python import indicators as ta
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


def prepare(frame: pd.DataFrame, params: TrendlineParams) -> pd.DataFrame:
    """Attach every causal series the EA reads on the last closed bar."""
    out = frame.copy()
    high, low, close = out["high"].to_numpy(), out["low"].to_numpy(), out["close"].to_numpy()
    out["atr_trend"] = ta.wilder_atr(high, low, close, params.length)
    out["atr_sl"] = ta.wilder_atr(high, low, close, params.sl_atr_period)
    out["atr_trail"] = ta.wilder_atr(high, low, close, params.trail_atr_period)
    slope = ta.slope_series(
        close, out["atr_trend"].to_numpy(), params.length, params.slope_mult, params.slope_method
    )
    confirm = params.confirm_atr * out["atr_trend"].to_numpy()
    buy, sell, last_ph, last_pl = ta.trendline_state(
        high, low, close, slope, params.length, params.replay_bars, confirm
    )
    out["last_ph"] = last_ph
    out["last_pl"] = last_pl
    out["breakout_buy"] = buy
    out["breakout_sell"] = sell

    adx, pdi, mdi = ta.wilder_adx(high, low, close, params.adx_period)
    out["adx"], out["pdi"], out["mdi"] = adx, pdi, mdi
    out["ema"] = ta.ema(close, params.ema_period)
    htf_bull, htf_bear = filters.htf_trend(
        out["ts"], close, params.htf_minutes, params.htf_ema_period, params.ema_slope_bars
    )
    out["htf_bull"], out["htf_bear"] = htf_bull, htf_bear

    bars = np.arange(len(out))
    ema = out["ema"].to_numpy()
    rising: np.ndarray = np.zeros(len(out), dtype=bool)
    falling: np.ndarray = np.zeros(len(out), dtype=bool)
    lag = params.ema_slope_bars
    rising[lag:] = ema[lag:] > ema[:-lag]
    falling[lag:] = ema[lag:] < ema[:-lag]
    ema_bull = (close > ema) & rising
    ema_bear = (close < ema) & falling
    adx_ok = np.isfinite(adx) & (adx >= params.adx_min)
    di_bull = pdi > mdi
    di_bear = mdi > pdi

    mode = params.trend_filter
    if mode == "off":
        buy_ok: np.ndarray = np.ones(len(out), dtype=bool)
        sell_ok: np.ndarray = np.ones(len(out), dtype=bool)
    elif mode == "adx":
        buy_ok = adx_ok & (di_bull if params.adx_direction else True)
        sell_ok = adx_ok & (di_bear if params.adx_direction else True)
    elif mode == "ema":
        buy_ok, sell_ok = ema_bull, ema_bear
    elif mode == "adx_ema":
        buy_ok = adx_ok & (di_bull if params.adx_direction else True) & ema_bull
        sell_ok = adx_ok & (di_bear if params.adx_direction else True) & ema_bear
    else:  # htf_ema
        buy_ok, sell_ok = htf_bull, htf_bear

    if params.min_atr_pct > 0:
        vol_pct = out["atr_sl"].to_numpy() / close * 100.0
        vol_ok = np.isfinite(vol_pct) & (vol_pct >= params.min_atr_pct)
        buy_ok = buy_ok & vol_ok
        sell_ok = sell_ok & vol_ok

    # Chop filter: the trend filter above may already look at ADX, but the
    # monthly preset wants ADX *and* HTF alignment at the same time, which no
    # single mode expresses. This ANDs Wilder ADX onto whatever mode is active.
    if params.chop_filter:
        chop_ok = adx_ok & (di_bull | di_bear) if params.adx_direction else adx_ok
        buy_ok = buy_ok & chop_ok
        sell_ok = sell_ok & chop_ok

    # Breakout-bar confirmation. A trendline break on a quiet inside bar or on
    # a wick is where most false positives come from.
    confirm_ok: np.ndarray = np.ones(len(out), dtype=bool)
    if params.min_range_atr > 0 or params.volume_mult > 0:
        range_ok: np.ndarray = np.ones(len(out), dtype=bool)
        if params.min_range_atr > 0:
            bar_range = high - low
            range_ok = np.isfinite(out["atr_sl"].to_numpy()) & (
                bar_range >= params.min_range_atr * out["atr_sl"].to_numpy()
            )
        volume_ok: np.ndarray = np.ones(len(out), dtype=bool)
        if params.volume_mult > 0 and "volume" in out.columns:
            avg_volume = (
                pd.Series(out["volume"].to_numpy(), dtype=float)
                .rolling(20, min_periods=20)
                .mean()
                .to_numpy()
            )
            volume_ok = np.isfinite(avg_volume) & (
                out["volume"].to_numpy() > params.volume_mult * avg_volume
            )
        if params.min_range_atr > 0 and params.volume_mult > 0:
            confirm_ok = range_ok | volume_ok if params.confirm_logic == "or" else range_ok & volume_ok
        elif params.min_range_atr > 0:
            confirm_ok = range_ok
        else:
            confirm_ok = volume_ok

    buy_ok = buy_ok & confirm_ok
    sell_ok = sell_ok & confirm_ok

    out["buy_ok"] = buy_ok
    out["sell_ok"] = sell_ok
    out["signal_buy"] = out["breakout_buy"].to_numpy() & buy_ok
    out["signal_sell"] = out["breakout_sell"].to_numpy() & sell_ok
    out["bar"] = bars
    out["warmup"] = bars < max(2 * params.length + 1, params.adx_period * 2, params.ema_period)
    return out
