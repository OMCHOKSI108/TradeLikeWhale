"""Per-symbol state used by the shared-equity portfolio simulator."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.models import OpenPosition
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams

ARRAYS = ("open", "high", "low", "close", "ask_open", "ask_high", "ask_low", "ask_close")


@dataclass
class PortfolioState:
    symbol: str
    params: TrendlineParams
    data: pd.DataFrame
    arrays: dict = field(default_factory=dict)
    signals: dict = field(default_factory=dict)
    position: OpenPosition | None = None
    pending: dict | None = None
    mark: float = 0.0
    last_index: int = 0

    def __post_init__(self) -> None:
        self.arrays = {name: self.data[name].to_numpy() for name in ARRAYS}
        self.signals = {
            "buy": self.data["signal_buy"].to_numpy(),
            "sell": self.data["signal_sell"].to_numpy(),
            "warmup": self.data["warmup"].to_numpy(),
            "atr_sl": self.data["atr_sl"].to_numpy(),
            "atr_trail": self.data["atr_trail"].to_numpy(),
            "last_ph": self.data["last_ph"].to_numpy(),
            "last_pl": self.data["last_pl"].to_numpy(),
            "times": self.data["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy(),
            "stamps": pd.DatetimeIndex(pd.to_datetime(self.data["ts"], utc=True)),
            "weekday": pd.to_datetime(self.data["ts"], utc=True).dt.dayofweek.to_numpy(),
        }
        self.last_index = len(self.data) - 1
        self.mark = float(self.arrays["close"][0]) if len(self.data) else 0.0

    def floating(self) -> float:
        pos = self.position
        if pos is None:
            return 0.0
        direction = 1.0 if pos.side == "BUY" else -1.0
        return (self.mark - pos.entry_price) * direction * self.params.contract_size * pos.volume
