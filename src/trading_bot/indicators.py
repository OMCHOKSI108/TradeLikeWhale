import pandas as pd
import numpy as np

def calculate_rsi(df, period=14):
    """Calculate RSI indicator"""
    period = int(period)
    if period < 1: period = 1
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(df, fast=12, slow=26, signal=9):
    """Calculate MACD indicator"""
    ema_fast = df['close'].ewm(span=fast).mean()
    ema_slow = df['close'].ewm(span=slow).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal).mean()
    histogram = macd - signal_line
    return macd, signal_line, histogram

def calculate_bollinger_bands(df, period=20, std_dev=2):
    """Calculate Bollinger Bands"""
    period = int(period)
    if period < 1: period = 1
    sma = df['close'].rolling(window=period).mean()
    std = df['close'].rolling(window=period).std()
    upper_band = sma + (std * std_dev)
    lower_band = sma - (std * std_dev)
    return upper_band, sma, lower_band

def calculate_atr(df, period=14):
    """Calculate Average True Range"""
    period = int(period)
    if period < 1: period = 1
    tr1 = df['high'] - df['low']
    tr2 = abs(df['high'] - df['close'].shift(1))
    tr3 = abs(df['low'] - df['close'].shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return atr

def calculate_ema(df, period):
    """Calculate Exponential Moving Average"""
    period = int(period)
    if period < 1: period = 1
    return df['close'].ewm(span=period, adjust=False).mean()

def calculate_adx(df, period=14):
    """Calculate Average Directional Index (trend strength)"""
    period = int(period)
    if period < 1: period = 1
    high = df['high']
    low = df['low']
    close = df['close']
    
    plus_dm = high.diff()
    minus_dm = -low.diff()
    
    # Where condition replacement
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0
    
    tr = pd.DataFrame()
    tr['h-l'] = high - low
    tr['h-pc'] = abs(high - close.shift(1))
    tr['l-pc'] = abs(low - close.shift(1))
    tr = tr.max(axis=1)
    
    atr = tr.rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)
    
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = dx.rolling(window=period).mean()
    
    return adx, plus_di, minus_di

def calculate_stochastic(df, period=14):
    """Calculate Stochastic Oscillator"""
    period = int(period)
    if period < 1: period = 1
    low_min = df['low'].rolling(window=int(period)).min()
    high_max = df['high'].rolling(window=int(period)).max()
    
    k_percent = 100 * ((df['close'] - low_min) / (high_max - low_min))
    d_percent = k_percent.rolling(window=3).mean()
    
    return k_percent, d_percent

def calculate_momentum(df, period=10):
    """Calculate Momentum"""
    period = int(period)
    return df['close'].diff(period)

def calculate_roc(df, period=10):
    """Calculate Rate of Change"""
    # Fix: Use shift(period) for the denominator to avoid lookahead/incorrect calc if originally it was meant to be period
    # Original code: ((df['close'] - df['close'].shift(period)) / df['close'].shift(period)) * 100
    period = int(period)
    return ((df['close'] - df['close'].shift(period)) / df['close'].shift(period)) * 100

def add_all_indicators(df, config=None):
    """
    Add comprehensive set of indicators to dataframe.
    """
    if config is None:
        config = {
            'rsi_period': 14,
            'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9,
            'bb_period': 20, 'bb_std': 2,
            'atr_period': 14
        }
        
    df['rsi'] = calculate_rsi(df, config.get('rsi_period', 14))
    df['macd'], df['macd_signal'], df['macd_hist'] = calculate_macd(
        df, config.get('macd_fast', 12), config.get('macd_slow', 26), config.get('macd_signal', 9)
    )
    df['bb_upper'], df['bb_mid'], df['bb_lower'] = calculate_bollinger_bands(
        df, config.get('bb_period', 20), config.get('bb_std', 2)
    )
    df['atr'] = calculate_atr(df, config.get('atr_period', 14))
    
    # SMAs
    for period in [5, 10, 20, 50, 100, 200]:
        df[f'sma{period}'] = df['close'].rolling(window=period).mean()
        
    # EMAs
    for period in [9, 21, 50, 200]:
        df[f'ema{period}'] = calculate_ema(df, period)
        
    # ADX
    df['adx'], df['plus_di'], df['minus_di'] = calculate_adx(df, 14)
    
    # Stochastic
    df['stoch_k'], df['stoch_d'] = calculate_stochastic(df, 14)
    
    # Momentum
    df['momentum'] = calculate_momentum(df, 10)
    df['roc'] = calculate_roc(df, 10)
    
    # Volume
    df['volume_sma'] = df['volume'].rolling(window=20).mean()
    df['volume_ratio'] = df['volume'] / df['volume_sma']
    
    return df
