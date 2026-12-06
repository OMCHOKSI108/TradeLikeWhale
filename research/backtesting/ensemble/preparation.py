import pandas as pd
import numpy as np
from itertools import combinations

def prepare_backtest_df(df, params):
    """
    Calculate dynamic indicator columns for the ensemble signal.
    Call ONCE on the DataFrame before backtesting.
    """
    df = df.copy()
    ema_fast_period = int(params.get('ema_fast', 50))
    ema_slow_period = int(params.get('ema_slow', 200))
    df['ema_fast_opt'] = df['close'].ewm(span=ema_fast_period, adjust=False).mean()
    df['ema_slow_opt'] = df['close'].ewm(span=ema_slow_period, adjust=False).mean()
    rsi_period = max(1, int(params.get('rsi_period', 14)))
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=rsi_period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
    rs = gain / loss
    df['rsi_opt'] = 100 - 100 / (1 + rs)
    macd_fast = int(params.get('macd_fast', 12))
    macd_slow = int(params.get('macd_slow', 26))
    macd_sig = int(params.get('macd_sig', 9))
    ema_f = df['close'].ewm(span=macd_fast).mean()
    ema_s = df['close'].ewm(span=macd_slow).mean()
    df['macd_opt'] = ema_f - ema_s
    df['macd_signal_opt'] = df['macd_opt'].ewm(span=macd_sig).mean()
    bb_period = max(1, int(params.get('bb_period', 20)))
    bb_std = float(params.get('bb_std', 2.0))
    sma = df['close'].rolling(window=bb_period).mean()
    std = df['close'].rolling(window=bb_period).std()
    df['bb_upper_opt'] = sma + std * bb_std
    df['bb_lower_opt'] = sma - std * bb_std
    mom_period = max(1, int(params.get('momentum_period', 10)))
    df['momentum_opt'] = df['close'].diff(mom_period)
    vol_period = max(1, int(params.get('volume_period', 20)))
    df['vol_sma_opt'] = df['volume'].rolling(window=vol_period).mean()
    df['vol_ratio_opt'] = df['volume'] / df['vol_sma_opt']
    df = df.dropna().reset_index(drop=True)
    return df
