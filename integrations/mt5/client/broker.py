"""Linux-compatible client for the isolated terminal gateway."""

from dataclasses import asdict
from datetime import datetime

import httpx

from backend.brokers.base import OrderResult, normalize_order_result


class GatewayBroker:
    name = "mt5"

    def __init__(self, url, token):
        self.client = httpx.Client(
            base_url=url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=httpx.Timeout(5, connect=2),
        )

    def read(self, path, **params):
        response = self.client.get(f"/v1/{path}", params=params)
        response.raise_for_status()
        return response.json()

    def write(self, path, payload):
        # Never automatically retry a broker mutation.
        response = self.client.post(f"/v1/{path}", json=payload)
        response.raise_for_status()
        return response.json()

    def symbols(self):
        return self.read("symbols")

    def account_id(self):
        return str(self.read("account")["login"])

    def account(self):
        return self.read("account")

    def positions(self):
        return self.read("positions")

    def history(self):
        return self.read("history")

    def metadata(self, symbol):
        return self.read("metadata", symbol=symbol)

    def symbol_info(self, symbol):
        return self.metadata(symbol)

    def candles(
        self, symbol, timeframe, *, start: datetime | None = None, end: datetime | None = None
    ):
        params = {"symbol": symbol, "timeframe": timeframe}
        if start is not None:
            params["start"] = start.isoformat()
        if end is not None:
            params["end"] = end.isoformat()
        return self.read("candles", **params)

    def quotes(self, symbols):
        return self.read("quotes", symbols=",".join(symbols))

    def submit(self, intent):
        payload = {key: str(value) for key, value in asdict(intent).items()}
        try:
            return normalize_order_result(intent.request_id, self.write("submit", payload))
        except (httpx.TimeoutException, httpx.NetworkError):
            return OrderResult(intent.request_id, "unknown")

    def place(self, intent):
        return self.submit(intent)

    def reconcile(self, request_id):
        return normalize_order_result(request_id, self.read("reconcile", request_id=request_id))

    def close(self, ticket) -> OrderResult:
        try:
            return normalize_order_result(str(ticket), self.write("close", {"ticket": str(ticket)}))
        except (httpx.TimeoutException, httpx.NetworkError):
            return OrderResult(str(ticket), "unknown")

    def modify(self, ticket, sl, tp) -> OrderResult:
        try:
            return normalize_order_result(
                str(ticket), self.write("modify", {"ticket": str(ticket), "sl": sl, "tp": tp})
            )
        except (httpx.TimeoutException, httpx.NetworkError):
            return OrderResult(str(ticket), "unknown")

    def close_connection(self):
        self.client.close()
