"""Pure per-bar decision contract shared by the simple backtester and live runtime.

A strategy adapter only has to return a :class:`Decision` for a closed bar.  It
must never read future rows, call a broker, or mutate its inputs.  Keeping the
contract this small is what makes the live/backtest parity test possible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Protocol

import pandas as pd

ACTIONS = frozenset({"BUY", "SELL", "HOLD"})


def _number(value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return 0.0
    return result if math.isfinite(result) else 0.0


def _positive(value: Any) -> float | None:
    number = _number(value)
    return number if number > 0 else None


@dataclass(frozen=True, slots=True)
class Decision:
    """One strategy decision for one closed bar."""

    action: str = "HOLD"
    atr: float = 0.0
    sl_distance: float | None = None
    tp_distance: float | None = None

    def __post_init__(self) -> None:
        if self.action not in ACTIONS:
            raise ValueError(f"Unsupported action: {self.action}")
        if self.action == "HOLD":
            return
        if self.sl_distance is None or self.tp_distance is None:
            raise ValueError("Entry decisions need stop and target distances")
        if self.sl_distance <= 0 or self.tp_distance <= 0:
            raise ValueError("Stop and target distances must be positive")

    @property
    def is_entry(self) -> bool:
        return self.action in {"BUY", "SELL"}


class Decider(Protocol):
    """Structural contract accepted by the engine (real or scripted)."""

    strategy_id: str

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame: ...

    def at(self, prepared: pd.DataFrame, index: int) -> Decision: ...


def from_runtime(payload: dict[str, Any] | None) -> Decision:
    """Normalise a strategy adapter dictionary without inventing stop levels."""
    payload = payload or {}
    action = str(payload.get("action") or "HOLD").upper()
    if action not in ACTIONS:
        action = "HOLD"
    atr = _number(payload.get("atr"))
    sl_distance = _positive(payload.get("sl_distance"))
    tp_distance = _positive(payload.get("tp_distance"))
    if action != "HOLD" and (sl_distance is None or tp_distance is None):
        return Decision("HOLD", atr)
    return Decision(action, atr, sl_distance, tp_distance)


__all__ = ["ACTIONS", "Decision", "Decider", "from_runtime"]
