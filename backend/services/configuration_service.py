"""Configuration validation and runtime-state preservation policy."""

from collections.abc import Callable
from typing import Any


class ConfigurationService:
    def __init__(
        self,
        *,
        load_config: Callable[[], Any],
        save_config: Callable[[Any], None],
        validate_parameters: Callable[[dict[str, Any]], None],
    ) -> None:
        self._load_config = load_config
        self._save_config = save_config
        self._validate_parameters = validate_parameters

    def update(self, body: Any) -> Any:
        if body.trading_mode not in {"paper", "live"}:
            raise ValueError(f"Unsupported trading mode: {body.trading_mode}")
        for value in body.strategy_params.values():
            if isinstance(value, dict):
                self._validate_parameters(value)
        self._validate_parameters(
            {
                key: value
                for key, value in body.strategy_params.items()
                if not isinstance(value, dict)
            }
        )
        current = self._load_config()
        body.active_strategy_name = current.active_strategy_name
        body.is_running = current.is_running
        self._save_config(body)
        return body
