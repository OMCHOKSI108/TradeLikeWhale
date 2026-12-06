import json
from pathlib import Path
from typing import Any

from core.strategies.parameters import validate_parameters
from core.strategies.registry import load, names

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


def resolve(config, symbol, document=None):
    parameters: dict[str, Any] = DEFAULTS.copy()
    timeframe = "1hr"
    report = Path("reports/startegy.json")
    if report.is_file():
        original = json.loads(report.read_text())
        entry = original.get(
            symbol, original.get(symbol.replace("#", "").replace(".m", "").replace("c", ""), {})
        )
        parameters.update(entry.get("params", entry))
        timeframe = entry.get("best_timeframe", timeframe)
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
