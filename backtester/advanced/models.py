"""Configuration models for centralized monthly-reset Advanced backtests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class AdvancedConfig:
    """Strategy-agnostic monthly-reset simulation settings."""

    strategy: str = "Luxalgo"
    sizing: str = "risk_percent"
    lot: float = 0.01
    risk_percent: float = 5.0
    initial_balance: float = 100.0
    max_loss_per_trade: float = 5.0
    monthly_reset_balance: float = 100.0
    leverage: float | None = None
    maintenance_margin_rate: float | None = None
    broker: str = "delta"
    parameters: dict[str, Any] | None = None
    start: str | None = None
    end: str | None = None
    csv: str | None = None
    weekon: bool = False

    def __post_init__(self) -> None:
        if not self.strategy or not self.strategy.strip():
            raise ValueError("strategy must be non-empty")
        if self.sizing not in {"fixed", "risk_percent"}:
            raise ValueError("sizing must be fixed or risk_percent")
        if self.lot <= 0:
            raise ValueError("lot must be positive")
        if not 0 < self.risk_percent <= 100:
            raise ValueError("risk_percent must be in (0, 100]")
        if self.initial_balance <= 0 or self.monthly_reset_balance <= 0:
            raise ValueError("balances must be positive")
        if self.max_loss_per_trade < 0:
            raise ValueError("max_loss_per_trade must not be negative")
        if self.leverage is not None and self.leverage <= 0:
            raise ValueError("leverage must be positive")
        if self.maintenance_margin_rate is not None and self.maintenance_margin_rate < 0:
            raise ValueError("maintenance_margin_rate must not be negative")
        if self.broker not in {"mt5", "delta", "both"}:
            raise ValueError("broker must be mt5, delta, or both")


@dataclass(frozen=True, slots=True)
class LuxAlgoAdvancedConfig:
    """Explicit LuxAlgo compatibility settings layered on the Pine signals."""

    strategy_id: str = "LUXALGO"
    length: int = 14
    mult: float = 1.0
    calc_method: str = "Atr"
    stop_atr_period: int = 14
    stop_atr_mult: float = 1.5
    risk_reward: float = 5.0
    risk_percent: float = 5.0
    initial_balance: float = 100.0
    max_loss_per_trade: float = 5.0
    monthly_reset_balance: float = 100.0
    leverage: float | None = None
    broker: str = "delta"

    def __post_init__(self) -> None:
        if self.length < 1 or self.stop_atr_period < 1:
            raise ValueError("LuxAlgo lengths must be positive")
        if self.mult < 0 or self.stop_atr_mult <= 0 or self.risk_reward <= 0:
            raise ValueError("LuxAlgo slope, stop and target settings are invalid")
        if self.calc_method not in {"Atr", "Stdev", "Linreg"}:
            raise ValueError("calc_method must be Atr, Stdev, or Linreg")
        if not 0 < self.risk_percent <= 100:
            raise ValueError("risk_percent must be in (0, 100]")
        if self.initial_balance <= 0 or self.monthly_reset_balance <= 0:
            raise ValueError("balances must be positive")
        if self.max_loss_per_trade <= 0:
            raise ValueError("max_loss_per_trade must be positive")
        if self.leverage is not None and self.leverage <= 0:
            raise ValueError("leverage must be positive")
        if self.broker != "delta":
            raise ValueError("Advanced LuxAlgo runs are restricted to Delta")


__all__ = ["AdvancedConfig", "LuxAlgoAdvancedConfig"]
