"""Persisted, worker-reconciled live state for individual strategies."""

from collections.abc import Callable, Sequence
from typing import Any


class StrategyActivationService:
    def __init__(
        self,
        *,
        read_state: Callable[[str, Any], Any],
        write_state: Callable[[str, Any], None],
    ) -> None:
        self._read_state = read_state
        self._write_state = write_state

    @staticmethod
    def _key(name: str) -> str:
        return f"strategy_activation:{name}"

    def get(self, name: str) -> dict[str, Any]:
        raw = self._read_state(self._key(name), {}) or {}
        return {
            "strategy": name,
            "desired_enabled": bool(raw.get("desired_enabled", False)),
            "status": raw.get("status", "stopped"),
            "symbols": list(raw.get("symbols", [])),
            "last_error": raw.get("last_error"),
        }

    def list(self, names: Sequence[str]) -> dict[str, dict[str, Any]]:
        return {name: self.get(name) for name in names}

    def reset_for_worker(self, names: Sequence[str]) -> None:
        for name in names:
            current = self.get(name)
            if current["desired_enabled"]:
                self._mark(name, "starting", None)
            else:
                self._mark(name, "stopped", None)

    def set_enabled(self, name: str, enabled: bool, symbols: Sequence[str]) -> dict[str, Any]:
        current = self.get(name)
        state = {
            **current,
            "desired_enabled": enabled,
            "status": "starting" if enabled else "stopping",
            "symbols": list(dict.fromkeys(symbols)),
            "last_error": None,
        }
        self._write_state(
            self._key(name), {key: value for key, value in state.items() if key != "strategy"}
        )
        return state

    def mark_running(self, name: str) -> dict[str, Any]:
        return self._mark(name, "running", None)

    def mark_stopped(self, name: str) -> dict[str, Any]:
        return self._mark(name, "stopped", None)

    def mark_error(self, name: str, error: str) -> dict[str, Any]:
        return self._mark(name, "error", error)

    def _mark(self, name: str, status: str, error: str | None) -> dict[str, Any]:
        current = self.get(name)
        state = {**current, "status": status, "last_error": error}
        self._write_state(
            self._key(name), {key: value for key, value in state.items() if key != "strategy"}
        )
        return state
