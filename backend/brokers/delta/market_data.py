"""Delta market-data reads: symbols, metadata, quotes, and candles."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

import httpx

from backend.brokers.delta.candles import candle_query
from backend.brokers.delta.constants import TIMEFRAMES


class DeltaMarketData:
    """Read-only surface mixed into :class:`DeltaBroker`."""

    QUOTE_FRESHNESS_SECONDS = 300

    _products: dict[str, dict[str, Any]]
    _request: Any

    def symbols(self) -> list[str]:
        products = self._request("GET", "/v2/products", params={"page_size": 200})
        if isinstance(products, dict):
            products = products.get("data", [])
        live = [
            p
            for p in products
            if p.get("state") == "live" and p.get("trading_status") == "operational"
        ]
        self._products = {p["symbol"]: p for p in live if p.get("symbol")}
        return sorted(self._products)

    def _product(self, symbol: str) -> dict[str, Any]:
        if symbol not in self._products:
            product = self._request("GET", f"/v2/products/{symbol}")
            self._products[symbol] = product
        return self._products[symbol]

    def metadata(self, symbol: str) -> dict[str, Any]:
        product = self._product(symbol)
        max_size = int(product.get("position_size_limit") or 0) or 1_000_000
        tick = float(product.get("tick_size") or 0)
        initial_margin = float(product.get("initial_margin") or 0)
        maintenance_margin = float(product.get("maintenance_margin") or 0)
        return {
            "symbol": product["symbol"],
            "volume_min": 1,
            "volume_max": max_size,
            "volume_step": 1,
            "tick_size": tick,
            "tick_value": tick,
            "contract_size": float(product.get("contract_value") or 1),
            "digits": max(0, len(str(product.get("tick_size", "1")).split(".")[-1])),
            "point": tick,
            "leverage": 100.0 / initial_margin if initial_margin > 0 else 0.0,
            "maintenance_margin_rate": maintenance_margin / 100.0,
            "maker_fee_rate": float(product.get("maker_commission_rate") or 0),
            "taker_fee_rate": float(product.get("taker_commission_rate") or 0),
        }

    symbol_info = metadata

    def quotes(self, symbols: list[str]) -> list[dict[str, Any]]:
        items = []
        for symbol in symbols[:10]:
            try:
                ticker = self._request("GET", f"/v2/tickers/{symbol}")
                quotes = ticker.get("quotes") or {}
                bid = float(quotes.get("best_bid") or ticker.get("close") or 0)
                ask = float(quotes.get("best_ask") or ticker.get("close") or bid)
                if not bid or not ask:
                    raise ValueError("empty ticker")
                close = float(ticker.get("close") or bid)
                change_percent = float(ticker.get("ltp_change_24h") or 0)
                previous = close / (1 + change_percent / 100) if change_percent > -100 else close
                raw_timestamp = float(ticker.get("timestamp") or time.time())
                server_time = int(
                    raw_timestamp / 1000 if raw_timestamp > 10_000_000_000 else raw_timestamp
                )
                product = self._product(symbol)
                items.append(
                    {
                        "symbol": symbol,
                        "broker_symbol": symbol,
                        "available": True,
                        "bid": bid,
                        "ask": ask,
                        "price": close,
                        "digits": self.metadata(symbol)["digits"],
                        "spread": max(0.0, ask - bid),
                        "description": symbol,
                        "day_open": float(ticker.get("open") or previous),
                        "prev_close": previous,
                        "change": close - previous,
                        "change_percent": change_percent,
                        "server_time": server_time,
                        "market_open": bool(
                            product.get("state") == "live"
                            and product.get("trading_status") == "operational"
                            and time.time() - server_time <= self.QUOTE_FRESHNESS_SECONDS
                        ),
                    }
                )
            except (httpx.HTTPError, KeyError, TypeError, ValueError):
                items.append({"symbol": symbol, "available": False})
        return items

    def candles(
        self,
        symbol: str,
        timeframe: str,
        *,
        start: datetime | int | float | None = None,
        end: datetime | int | float | None = None,
    ) -> dict[str, Any]:
        resolution = TIMEFRAMES.get(timeframe, timeframe)
        query = candle_query(resolution, start, end)
        result = self._request(
            "GET",
            "/v2/history/candles",
            params={
                "resolution": resolution,
                "symbol": symbol,
                **query,
            },
        )
        return {"bars": sorted(result, key=lambda bar: bar["time"])}
