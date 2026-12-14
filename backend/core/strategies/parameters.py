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

# Hyperparameter families that are not plain numbers. Ensemble configs only use
# numeric knobs, but research strategies (the trendline adapter) also carry
# enum choices and a weekday list. Keeping this list explicit means a typo in a
# numeric knob still fails loudly.
ENUM_KEYS = {
    "preset",
    "slope_method",
    "sl_mode",
    "trend_filter",
    "confirm_logic",
}
WEEKDAY_KEYS = {"no_trade_weekdays"}


def validate_parameters(parameters):
    for key, value in parameters.items():
        if key in ENUM_KEYS:
            if not isinstance(value, str) or not value:
                raise ValueError(f"{key} must be a non-empty string")
            continue

        if key in WEEKDAY_KEYS:
            if not isinstance(value, (list, tuple)) or not all(
                isinstance(day, int) and 0 <= day <= 6 for day in value
            ):
                raise ValueError(f"{key} must be a list of weekday numbers 0-6")
            continue

        if key == "weekon":
            if not isinstance(value, bool):
                raise ValueError("weekon must be boolean")
            continue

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
        positive_keys = {
            "sl_atr",
            "tp_atr",
            "bb_std",
            "signal_threshold",
            "initial_balance",
            "monthly_reset_balance",
        }
        if key in positive_keys:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{key} must be positive")
    if "timeframe" in parameters and parameters["timeframe"] not in TIMEFRAMES:
        raise ValueError("Unsupported timeframe")
    for prefix in ["ema", "macd"]:
        if parameters.get(f"{prefix}_fast", 1) >= parameters.get(f"{prefix}_slow", 5001):
            raise ValueError(f"{prefix} fast period must be shorter than slow period")
