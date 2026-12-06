import pandas as pd
import numpy as np
from itertools import combinations

def simulate_real_ensemble(row, params):
    """
    7-Signal Weighted Ensemble using REAL Technical Indicators.
    Returns  1 (BUY), -1 (SELL), or 0 (HOLD).
    """
    w_trend = params.get('w_trend', 1.0)
    w_rsi = params.get('w_rsi', 1.0)
    w_stoch = params.get('w_stoch', 1.0)
    w_macd = params.get('w_macd', 1.0)
    w_bb = params.get('w_bb', 1.0)
    w_mom = params.get('w_momentum', 0.0)
    w_vol = params.get('w_volume', 0.0)
    adx_val = row.get('adx', 0)
    adx_ok = adx_val > params.get('adx_threshold', 25)
    sig_trend = 0
    if adx_ok:
        ema_fast = row.get('ema_fast_opt', 0)
        ema_slow = row.get('ema_slow_opt', 0)
        close = row['close']
        if ema_fast > ema_slow and close > ema_fast:
            sig_trend = 1
        elif ema_fast < ema_slow and close < ema_fast:
            sig_trend = -1
    sig_rsi = 0
    rsi = row.get('rsi_opt', 50)
    if rsi < params.get('rsi_lower', 30):
        sig_rsi = 1
    elif rsi > params.get('rsi_upper', 70):
        sig_rsi = -1
    sig_stoch = 0
    stoch_k = row.get('stoch_k', 50)
    if stoch_k < params.get('stoch_lower', 20):
        sig_stoch = 1
    elif stoch_k > params.get('stoch_upper', 80):
        sig_stoch = -1
    sig_macd = 0
    macd_val = row.get('macd_opt', 0)
    macd_signal = row.get('macd_signal_opt', 0)
    if macd_val > macd_signal:
        sig_macd = 1
    elif macd_val < macd_signal:
        sig_macd = -1
    sig_bb = 0
    bb_upper = row.get('bb_upper_opt', 0)
    bb_lower = row.get('bb_lower_opt', 0)
    close = row['close']
    if close < bb_lower:
        sig_bb = 1
    elif close > bb_upper:
        sig_bb = -1
    sig_mom = 0
    mom = row.get('momentum_opt', 0)
    mom_thresh = params.get('momentum_threshold', 0)
    if mom > mom_thresh:
        sig_mom = 1
    elif mom < -mom_thresh:
        sig_mom = -1
    sig_vol = 0
    vol_ratio = row.get('vol_ratio_opt', 1.0)
    vol_thresh = params.get('volume_threshold', 1.2)
    if vol_ratio > vol_thresh:
        sig_vol = 1
    score = sig_trend * w_trend + sig_rsi * w_rsi + sig_stoch * w_stoch + sig_macd * w_macd + sig_bb * w_bb + sig_mom * w_mom + sig_vol * w_vol
    if params.get('use_multitf_filter', False):
        ema_slow_val = row.get('ema_slow_opt', 0)
        if row['close'] < ema_slow_val and score > 0:
            score = 0
        if row['close'] > ema_slow_val and score < 0:
            score = 0
    threshold = params.get('signal_threshold', 0.5)
    if score > threshold:
        return 1
    elif score < -threshold:
        return -1
    return 0
