"""Validated strategy-document mutations owned by the backend service layer."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from jsonschema import validate

from backend.core.strategies.parameters import validate_parameters
from backend.shared.persistence.state import write_state
from strategies.registry import ROOT


class StrategyMutationService:
    """Validate and persist dashboard strategy-document updates."""

    def __init__(
        self,
        load_strategy: Callable[[str], dict[str, Any]],
        write_strategy_state: Callable[[str, dict[str, Any]], None] = write_state,
    ) -> None:
        self._load_strategy = load_strategy
        self._write_strategy_state = write_strategy_state

    def update(self, name: str, document: dict[str, Any]) -> dict[str, str]:
        self._load_strategy(name)
        schema = json.loads((ROOT / name / "schema.json").read_text())
        validate(document, schema)
        for config in document["symbols"].values():
            validate_parameters(config.get("hyperparameters", {}))
        self._write_strategy_state(f"strategy:{name}", document)
        return {"status": "updated", "strategy": name}


__all__ = ["StrategyMutationService"]
