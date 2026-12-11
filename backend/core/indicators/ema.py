def calculate_ema(df, period):
    """Calculate Exponential Moving Average"""
    period = int(period)
    if period < 1:
        period = 1
    return df["close"].ewm(span=period, adjust=False).mean()
