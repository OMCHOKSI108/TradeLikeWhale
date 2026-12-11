from typing import Any

from backend.core.strategies.parameters import validate_parameters
from strategies.registry import load, names, spec

DEFAULTS = {
    "ema_fast": 50,
    "ema_slow": 200,
    "rsi_period": 14,
    "bb_period": 20,
    "bb_std": 2,
    "rsi_lower": 30,
    "rsi_upper": 70,
    "sl_atr": 1.5,
    "tp_atr": 2,
}

YAML_ALIASES = {"Technical_Ensemble": "EnsembleBestStrategy"}


def _yaml_defaults(strategy_name: str, symbol: str) -> tuple[dict[str, Any], str | None]:
    canonical_name = YAML_ALIASES.get(strategy_name, strategy_name)
    if canonical_name not in names():
        return {}, None

    overrides = spec(canonical_name).get("overrides", {})
    if not isinstance(overrides, dict):
        return {}, None
    entry = overrides.get(symbol, {})
    if not isinstance(entry, dict):
        return {}, None
    parameters = entry.get("params", entry)
    if not isinstance(parameters, dict):
        return {}, None
    timeframe = entry.get("timeframe")
    if timeframe is not None and not isinstance(timeframe, str):
        raise ValueError(f"Strategy {canonical_name} has an invalid timeframe override")
    return dict(parameters), timeframe


def resolve(config, symbol, document=None):
    parameters: dict[str, Any] = DEFAULTS.copy()
    timeframe = "1hr"
    yaml_parameters, yaml_timeframe = _yaml_defaults(config.active_strategy_name, symbol)
    parameters.update(yaml_parameters)
    if yaml_timeframe is not None:
        timeframe = yaml_timeframe
    if document is None and config.active_strategy_name in names():
        document = load(config.active_strategy_name)
    if document:
        entry = document["symbols"].get(symbol, {})
        parameters.update(entry.get("hyperparameters", {}))
        timeframe = entry.get("timeframe", timeframe)
    parameters.update({k: v for k, v in config.strategy_params.items() if not isinstance(v, dict)})
    parameters.update(config.strategy_params.get(symbol, {}))
    timeframe = parameters.pop("timeframe", timeframe)
    validate_parameters(parameters | {"timeframe": timeframe})
    return parameters, timeframe
