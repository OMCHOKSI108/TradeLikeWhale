"""Delta Exchange India REST broker and market-data adapter."""

from __future__ import annotations

import json
import time
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

import httpx

from backend.brokers.base import OrderIntent, OrderResult, normalize_order_result
from backend.brokers.delta.auth import build_request_signature
from backend.brokers.delta.market_data import DeltaMarketData
from backend.brokers.delta.mutations import close_position, modify_position


class DeltaBroker(DeltaMarketData):
    name = "delta"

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
            headers.update(
                {
                    "api-key": self.api_key,
                    "timestamp": timestamp,
                    "signature": build_request_signature(
                        method=method,
                        timestamp=timestamp,
                        path=path,
                        query=query,
                        body=body,
                        api_secret=self.api_secret,
                    ),
                }
            )
        response = self.client.request(method, path + query, content=body, headers=headers)
        response.raise_for_status()
        document = response.json()
        if document.get("success") is False:
            raise RuntimeError(f"Delta API error: {document.get('error', document)}")
        return document.get("result", document)

    def account_id(self) -> str:
        return self.account_identifier

    def account(self) -> dict[str, float]:
        wallets = self._request("GET", "/v2/wallet/balances", auth=True)
        if not wallets:
            return {"balance": 0.0, "equity": 0.0, "margin_level": 0.0}
        wallet = next(
            (w for w in wallets if w.get("asset_symbol") in {"USD", "USDT", "INR"}), wallets[0]
        )
        balance = float(wallet.get("balance", wallet.get("available_balance", 0)))
        return {"balance": balance, "equity": balance, "margin_level": 0.0}

    def open_orders(self, *, symbol: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, str] = {"state": "open"}
        if symbol:
            params["product_id"] = str(self._product(symbol)["id"])
        result = self._request("GET", "/v2/orders", params=params, auth=True)
        if isinstance(result, dict):
            result = result.get("data", [])
        return list(result)

    def place_bracket(
        self,
        symbol: str,
        *,
        stop_loss: float,
        take_profit: float,
        stop_loss_limit: float | None = None,
        take_profit_limit: float | None = None,
        trigger_method: str = "mark_price",
    ) -> dict[str, Any]:
        product = self._product(symbol)
        stop_order: dict[str, str] = {
            "order_type": "limit_order" if stop_loss_limit is not None else "market_order",
            "stop_price": _price_string(stop_loss),
        }
        take_profit_order: dict[str, str] = {
            "order_type": "limit_order" if take_profit_limit is not None else "market_order",
            "stop_price": _price_string(take_profit),
        }
        if stop_loss_limit is not None:
            stop_order["limit_price"] = _price_string(stop_loss_limit)
        if take_profit_limit is not None:
            take_profit_order["limit_price"] = _price_string(take_profit_limit)
        return self._request(
            "POST",
            "/v2/orders/bracket",
            payload={
                "product_id": product["id"],
                "product_symbol": symbol,
                "stop_loss_order": stop_order,
                "take_profit_order": take_profit_order,
                "bracket_stop_trigger_method": trigger_method,
            },
            auth=True,
        )

    def positions(self) -> list[dict[str, Any]]:
        rows = self._request("GET", "/v2/positions/margined", auth=True)
        return [
            {
                "ticket": int(row["product_id"]),
                "symbol": row["product_symbol"],
                "type": "BUY" if float(row.get("size", 0)) > 0 else "SELL",
                "volume": abs(float(row.get("size", 0))),
                "price": float(row.get("entry_price") or 0),
                "open_price": float(row.get("entry_price") or 0),
                "sl": 0.0,
                "tp": 0.0,
                "profit": float(row.get("unrealized_pnl") or 0),
            }
            for row in rows
            if float(row.get("size", 0))
        ]

    def history(self) -> list[dict[str, Any]]:
        return []

    def submit(self, intent: OrderIntent) -> OrderResult:
        product = self._product(intent.symbol)
        size = int(Decimal(str(intent.volume)))
        if size < 1:
            raise ValueError("Delta order volume must be at least one contract")
        payload: dict[str, Any] = {
            "product_id": product["id"],
            "product_symbol": intent.symbol,
            "size": size,
            "side": intent.action.lower(),
            "order_type": "limit_order" if intent.price else "market_order",
            "client_order_id": intent.request_id[:32],
            "time_in_force": "ioc" if not intent.price else "gtc",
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

    place = submit

    def reconcile(self, request_id: str) -> OrderResult:
        result = self._request("GET", f"/v2/orders/client_order_id/{request_id[:32]}", auth=True)
        return normalize_order_result(request_id, result)

    def close(self, ticket: str) -> OrderResult:
        return close_position(self, ticket)

    def modify(self, ticket: str, sl: float | None, tp: float | None) -> OrderResult:
        return modify_position(self, ticket, sl, tp)

    def close_connection(self) -> None:
        self.client.close()


def _price_string(value: float) -> str:
    return format(Decimal(str(value)), "f")
