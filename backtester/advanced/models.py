"""Configuration and result models for the Advanced LuxAlgo run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LuxAlgoAdvancedConfig:
    """Explicit Advanced assumptions layered on the supplied Pine signals."""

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


__all__ = ["LuxAlgoAdvancedConfig"]
