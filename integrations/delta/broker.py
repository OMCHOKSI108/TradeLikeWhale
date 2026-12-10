"""Delta Exchange India REST broker and market-data adapter.

The adapter deliberately uses the REST API instead of CCXT so request signing,
timeouts, and ambiguous order outcomes stay visible to the worker.  Delta
orders use contract sizes (integer contracts), not MT5 lots.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from decimal import Decimal
from typing import Any, Literal, cast
from urllib.parse import urlencode

import httpx

from core.contracts.trading import OrderIntent, OrderResult

TIMEFRAMES = {
    "1min": "1m", "3min": "3m", "5min": "5m", "15min": "15m",
    "30min": "30m", "1hr": "1h", "2hr": "2h", "4hr": "4h",
    "6hr": "6h", "1day": "1d", "1week": "1w",
}


class DeltaBroker:
    def __init__(self, base_url: str, api_key: str, api_secret: str, account_id: str) -> None:
        if not base_url or not api_key or not api_secret or not account_id:
            raise RuntimeError(
                "Delta live trading requires DELTA_API_URL, DELTA_API_KEY, "
                "DELTA_API_SECRET, and DELTA_ACCOUNT_ID"
            )
        self.account_identifier = account_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Accept": "application/json", "User-Agent": "tradelikewhale-delta"},
            timeout=httpx.Timeout(10, connect=3),
        )
        self._products: dict[str, dict[str, Any]] = {}

    def _request(self, method: str, path: str, *, params=None, payload=None, auth=False):
        params = params or {}
        body = json.dumps(payload, separators=(",", ":")) if payload is not None else ""
        query = f"?{urlencode(params)}" if params else ""
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        if auth:
            timestamp = str(int(time.time()))
            message = method.upper() + timestamp + path + query + body
            headers.update({
                "api-key": self.api_key,
                "timestamp": timestamp,
                "signature": hmac.new(
                    self.api_secret.encode(), message.encode(), hashlib.sha256
                ).hexdigest(),
            })
        response = self.client.request(method, path + query, content=body, headers=headers)
        response.raise_for_status()
        document = response.json()
        if document.get("success") is False:
            raise RuntimeError(f"Delta API error: {document.get('error', document)}")
        return document.get("result", document)

    def symbols(self) -> list[str]:
        products = self._request("GET", "/v2/products", params={"page_size": 200})
        if isinstance(products, dict):
            products = products.get("data", [])
        live = [p for p in products if p.get("state") == "live" and p.get("trading_status") == "operational"]
        self._products = {p["symbol"]: p for p in live if p.get("symbol")}
        return sorted(self._products)

    def _product(self, symbol: str) -> dict[str, Any]:
        if symbol not in self._products:
            product = self._request("GET", f"/v2/products/{symbol}")
            self._products[symbol] = product
        return self._products[symbol]

    def account_id(self) -> str:
        return self.account_identifier

    def account(self) -> dict[str, float]:
        wallets = self._request("GET", "/v2/wallet/balances", auth=True)
        if not wallets:
            return {"balance": 0.0, "equity": 0.0, "margin_level": 0.0}
        wallet = next((w for w in wallets if w.get("asset_symbol") in {"USD", "USDT", "INR"}), wallets[0])
        balance = float(wallet.get("balance", wallet.get("available_balance", 0)))
        return {"balance": balance, "equity": balance, "margin_level": 0.0}

    def metadata(self, symbol: str) -> dict[str, Any]:
        product = self._product(symbol)
        max_size = int(product.get("position_size_limit") or 0) or 1_000_000
        tick = float(product.get("tick_size") or 0)
        return {
            "symbol": product["symbol"], "volume_min": 1, "volume_max": max_size,
            "volume_step": 1, "tick_size": tick, "tick_value": tick,
            "contract_size": float(product.get("contract_value") or 1),
            "digits": max(0, len(str(product.get("tick_size", "1")).split(".")[-1])),
            "point": tick,
        }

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
                items.append({
                    "symbol": symbol, "broker_symbol": symbol, "available": True,
                    "bid": bid, "ask": ask, "price": close,
                    "digits": self.metadata(symbol)["digits"], "spread": max(0.0, ask - bid),
                    "description": symbol, "day_open": float(ticker.get("open") or previous),
                    "prev_close": previous, "change": close - previous,
                    "change_percent": change_percent,
                    "server_time": int(ticker.get("timestamp") or time.time()),
                })
            except (httpx.HTTPError, KeyError, TypeError, ValueError):
                items.append({"symbol": symbol, "available": False})
        return items

    def candles(self, symbol: str, timeframe: str) -> dict[str, Any]:
        resolution = TIMEFRAMES.get(timeframe, timeframe)
        end = int(time.time())
        seconds = {"1m": 60, "3m": 180, "5m": 300, "15m": 900, "30m": 1800,
                   "1h": 3600, "2h": 7200, "4h": 14400, "6h": 21600, "1d": 86400, "1w": 604800}[resolution]
        result = self._request("GET", "/v2/history/candles", params={
            "resolution": resolution, "symbol": symbol, "start": end - seconds * 1000, "end": end,
        })
        return {"bars": sorted(result, key=lambda bar: bar["time"])}

    def positions(self) -> list[dict[str, Any]]:
        rows = self._request("GET", "/v2/positions/margined", auth=True)
        return [{
            "ticket": int(row["product_id"]), "symbol": row["product_symbol"],
            "type": "BUY" if float(row.get("size", 0)) > 0 else "SELL",
            "volume": abs(float(row.get("size", 0))), "price": float(row.get("entry_price") or 0),
            "open_price": float(row.get("entry_price") or 0), "sl": 0.0, "tp": 0.0,
            "profit": float(row.get("unrealized_pnl") or 0),
        } for row in rows if float(row.get("size", 0))]

    def history(self) -> list[dict[str, Any]]:
        return []

    def submit(self, intent: OrderIntent) -> OrderResult:
        product = self._product(intent.symbol)
        size = int(Decimal(str(intent.volume)))
        if size < 1:
            raise ValueError("Delta order volume must be at least one contract")
        payload: dict[str, Any] = {
            "product_id": product["id"], "product_symbol": intent.symbol, "size": size,
            "side": intent.action.lower(), "order_type": "limit_order" if intent.price else "market_order",
            "client_order_id": intent.request_id[:32], "time_in_force": "ioc" if not intent.price else "gtc",
            "reduce_only": False,
        }
        if intent.price:
            payload["limit_price"] = str(intent.price)
        if intent.stop_loss:
            payload["bracket_stop_loss_price"] = str(intent.stop_loss)
        if intent.take_profit:
            payload["bracket_take_profit_price"] = str(intent.take_profit)
        try:
            result = self._request("POST", "/v2/orders", payload=payload, auth=True)
            return OrderResult(intent.request_id, "accepted", str(result["id"]))
        except (httpx.TimeoutException, httpx.NetworkError):
            return OrderResult(intent.request_id, "unknown")

    def reconcile(self, request_id: str) -> OrderResult:
        result = self._request("GET", f"/v2/orders/client_order_id/{request_id[:32]}", auth=True)
        state = result.get("state")
        status = cast(
            Literal["accepted", "rejected", "unknown"],
            "accepted" if state in {"open", "pending", "closed"} else "rejected" if state == "cancelled" else "unknown",
        )
        return OrderResult(request_id, status, str(result.get("id")) if result.get("id") else None)

    def close(self, ticket: str) -> None:
        position = next((p for p in self.positions() if str(p["ticket"]) == str(ticket)), None)
        if not position:
            return
        product = self._product(position["symbol"])
        self._request("POST", "/v2/orders", payload={
            "product_id": product["id"], "product_symbol": position["symbol"],
            "size": int(position["volume"]), "side": "sell" if position["type"] == "BUY" else "buy",
            "order_type": "market_order", "reduce_only": True, "time_in_force": "ioc",
            "client_order_id": f"close-{ticket}-{int(time.time())}"[:32],
        }, auth=True)

    def modify(self, ticket: str, sl: float | None, tp: float | None) -> None:
        raise NotImplementedError("Delta stop modification requires the originating order id")

    def close_connection(self) -> None:
        self.client.close()
