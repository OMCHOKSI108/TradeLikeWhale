def calculate_roc(df, period=10):
    """Calculate Rate of Change"""
    period = int(period)
    return (df["close"] - df["close"].shift(period)) / df["close"].shift(period) * 100
