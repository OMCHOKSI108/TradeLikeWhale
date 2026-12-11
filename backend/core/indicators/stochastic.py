def calculate_stochastic(df, period=14):
    """Calculate Stochastic Oscillator"""
    period = int(period)
    if period < 1:
        period = 1
    low_min = df["low"].rolling(window=int(period)).min()
    high_max = df["high"].rolling(window=int(period)).max()
    k_percent = 100 * ((df["close"] - low_min) / (high_max - low_min))
    d_percent = k_percent.rolling(window=3).mean()
    return (k_percent, d_percent)
