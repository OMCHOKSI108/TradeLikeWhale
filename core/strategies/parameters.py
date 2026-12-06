import math

TIMEFRAMES = {
    "1min": 60,
    "5min": 300,
    "15min": 900,
    "30min": 1800,
    "1hr": 3600,
    "4hr": 14400,
    "1day": 86400,
}


def validate_parameters(parameters):
    for key, value in parameters.items():
        if key != "timeframe" and not isinstance(value, (int, float, bool)):
            raise ValueError(f"{key} must be numeric or boolean")

        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"{key} must be finite")
        if key.endswith(("_period", "_fast", "_slow", "_sig")):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 1 <= value <= 5000
            ):
                raise ValueError(f"{key} must be between 1 and 5000")
        if key in {"sl_atr", "tp_atr", "bb_std", "signal_threshold"}:
            if not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{key} must be positive")
    if "timeframe" in parameters and parameters["timeframe"] not in TIMEFRAMES:
        raise ValueError("Unsupported timeframe")
    for prefix in ["ema", "macd"]:
        if parameters.get(f"{prefix}_fast", 1) >= parameters.get(f"{prefix}_slow", 5001):
            raise ValueError(f"{prefix} fast period must be shorter than slow period")
