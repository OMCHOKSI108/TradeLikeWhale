"""Shared bid/ask bar projection for backtest execution engines."""

from __future__ import annotations


class Bar:
    __slots__ = (
        "open", "high", "low", "close", "bid_open", "bid_high", "bid_low",
        "bid_close", "ask_open", "ask_high", "ask_low", "ask_close",
    )

    def __init__(self, index: int, arrays: dict) -> None:
        self.open = self.bid_open = arrays["open"][index]
        self.high = self.bid_high = arrays["high"][index]
        self.low = self.bid_low = arrays["low"][index]
        self.close = self.bid_close = arrays["close"][index]
        self.ask_open = arrays["ask_open"][index]
        self.ask_high = arrays["ask_high"][index]
        self.ask_low = arrays["ask_low"][index]
        self.ask_close = arrays["ask_close"][index]
