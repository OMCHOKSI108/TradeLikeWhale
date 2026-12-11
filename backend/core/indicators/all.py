from .adx import calculate_adx
from .atr import calculate_atr
from .bollinger_bands import calculate_bollinger_bands
from .ema import calculate_ema
from .macd import calculate_macd
from .momentum import calculate_momentum
from .roc import calculate_roc
from .rsi import calculate_rsi
from .stochastic import calculate_stochastic


def add_all_indicators(df, config=None):
    """
    Add comprehensive set of indicators to dataframe.
    """
    if config is None:
        config = {
            "rsi_period": 14,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "bb_period": 20,
            "bb_std": 2,
            "atr_period": 14,
        }
    df["rsi"] = calculate_rsi(df, config.get("rsi_period", 14))
    df["macd"], df["macd_signal"], df["macd_hist"] = calculate_macd(
        df, config.get("macd_fast", 12), config.get("macd_slow", 26), config.get("macd_signal", 9)
    )
    df["bb_upper"], df["bb_mid"], df["bb_lower"] = calculate_bollinger_bands(
        df, config.get("bb_period", 20), config.get("bb_std", 2)
    )
    df["atr"] = calculate_atr(df, config.get("atr_period", 14))
    for period in [5, 10, 20, 50, 100, 200]:
        df[f"sma{period}"] = df["close"].rolling(window=period).mean()
    for period in [9, 21, 50, 200]:
        df[f"ema{period}"] = calculate_ema(df, period)
    df["adx"], df["plus_di"], df["minus_di"] = calculate_adx(df, 14)
    df["stoch_k"], df["stoch_d"] = calculate_stochastic(df, 14)
    df["momentum"] = calculate_momentum(df, 10)
    df["roc"] = calculate_roc(df, 10)
    df["volume_sma"] = df["volume"].rolling(window=20).mean()
    df["volume_ratio"] = df["volume"] / df["volume_sma"]
    return df
