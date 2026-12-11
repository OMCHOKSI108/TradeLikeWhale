def calculate_bollinger_bands(df, period=20, std_dev=2):
    """Calculate Bollinger Bands"""
    period = int(period)
    if period < 1:
        period = 1
    sma = df["close"].rolling(window=period).mean()
    std = df["close"].rolling(window=period).std()
    upper_band = sma + std * std_dev
    lower_band = sma - std * std_dev
    return (upper_band, sma, lower_band)
