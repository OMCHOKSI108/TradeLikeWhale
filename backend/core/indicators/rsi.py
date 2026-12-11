def calculate_rsi(df, period=14):
    """Calculate RSI indicator"""
    period = int(period)
    if period < 1:
        period = 1
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - 100 / (1 + rs)
    return rsi
