import pandas as pd


def calculate_atr(df, period=14):
    """Calculate Average True Range"""
    period = int(period)
    if period < 1:
        period = 1
    tr1 = df["high"] - df["low"]
    tr2 = abs(df["high"] - df["close"].shift(1))
    tr3 = abs(df["low"] - df["close"].shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return atr
