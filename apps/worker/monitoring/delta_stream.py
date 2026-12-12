"""Delta public stream publisher owned by the trading worker."""

from __future__ import annotations

from backend.brokers.delta.streaming import DeltaMarketDataCache, DeltaPublicStream
from backend.services.market_data_bus import MarketDataBus
from backend.services.watchlist_service import DEFAULT_DELTA_WATCHLIST


def sync_delta_stream(current, settings, read_state):
    should_run = settings.trading_mode == "live" and settings.trading_provider == "delta"
    if not should_run:
        if current is not None:
            current.stop()
        return None
    if current is None:
        current = DeltaStreamPublisher()
        current.start()
    state = read_state("watchlist:delta", None)
    symbols = state.get("symbols", []) if isinstance(state, dict) else DEFAULT_DELTA_WATCHLIST
    current.set_symbols(set(symbols))
    return current


class DeltaStreamPublisher:
    def __init__(self, bus: MarketDataBus | None = None) -> None:
        self.cache = DeltaMarketDataCache()
        self.bus = bus or MarketDataBus()
        self.stream = DeltaPublicStream(self._on_message)

    def start(self) -> None:
        self.stream.start()

    def stop(self) -> None:
        self.stream.stop()

    def set_symbols(self, symbols: set[str]) -> None:
        self.stream.set_symbols(symbols)

    def _on_message(self, message: dict) -> None:
        if self.cache.apply(message):
            record = self.cache.snapshot({message["sy"]}).get(message["sy"])
            if record is not None:
                self.bus.publish(record)
