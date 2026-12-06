def calculate_momentum(df, period=10):
    """Calculate Momentum"""
    period = int(period)
    return df["close"].diff(period)
