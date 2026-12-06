import pandas as pd


def calculate_adx(df, period=14):
    """Calculate Average Directional Index (trend strength)"""
    period = int(period)
    if period < 1:
        period = 1
    high = df["high"]
    low = df["low"]
    close = df["close"]
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0
    tr = pd.DataFrame()
    tr["h-l"] = high - low
    tr["h-pc"] = abs(high - close.shift(1))
    tr["l-pc"] = abs(low - close.shift(1))
    tr = tr.max(axis=1)
    atr = tr.rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = dx.rolling(window=period).mean()
    return (adx, plus_di, minus_di)
