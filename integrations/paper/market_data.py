"""Paper market-data reads: deterministic symbols, metadata, and quotes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def digits_for(symbol: str) -> int:
    if symbol.startswith(("BTC", "ETH", "GOLD", "XAU")):
        return 2
    return 3 if "JPY" in symbol else 5


class PaperMarketData:
    """Read-only surface mixed into :class:`PaperBroker`."""

    state: dict[str, Any]

    def contract_size(self, symbol: str) -> float:
        raise NotImplementedError

    def symbols(self) -> list[str]:
        return ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]

    def metadata(self, symbol: str) -> dict[str, float | int]:
        digits = digits_for(symbol)
        point = 10**-digits
        return {
            "volume_min": 0.01,
            "volume_max": 100.0,
            "volume_step": 0.01,
            "tick_size": point,
            "tick_value": point,
            "contract_size": self.contract_size(symbol),
            "digits": digits,
            "point": point,
        }

    def symbol_info(self, symbol: str) -> dict[str, float | int]:
        return self.metadata(symbol)

    def quotes(self, symbols: list[str]) -> list[dict[str, Any]]:
        refs, items = self.state.get("day_references", {}), []
        for symbol in symbols[:50]:
            q = self.state["quotes"].get(symbol)
            if not q:
                items.append({"symbol": symbol, "available": False})
                continue
            bid, ask = float(q["bid"]), float(q["ask"])
            digits = digits_for(symbol)
            ref = float(refs.get(symbol, bid) or bid)
            change = round(bid - ref, digits)
            items.append(
                {
                    "symbol": symbol,
                    "broker_symbol": symbol,
                    "available": True,
                    "bid": bid,
                    "ask": ask,
                    "price": bid,
                    "digits": digits,
                    "spread": round(max(0.0, ask - bid), digits),
                    "description": symbol,
                    "day_open": ref,
                    "prev_close": ref,
                    "change": change,
                    "change_percent": round((change / ref) * 100, 4) if ref else 0.0,
                    "server_time": int(datetime.now(UTC).timestamp()),
                }
            )
        return items
