"""Linux-compatible client for the isolated terminal gateway."""

from dataclasses import asdict

import httpx

from core.contracts.trading import OrderResult


class GatewayBroker:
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

    def candles(self, symbol, timeframe):
        return self.read("candles", symbol=symbol, timeframe=timeframe)

    def quotes(self, symbols):
        return self.read("quotes", symbols=",".join(symbols))

    def submit(self, intent):
        payload = {key: str(value) for key, value in asdict(intent).items()}
        try:
            return OrderResult(**self.write("submit", payload))
        except (httpx.TimeoutException, httpx.NetworkError):
            return OrderResult(intent.request_id, "unknown")

    def reconcile(self, request_id):
        return OrderResult(**self.read("reconcile", request_id=request_id))

    def close(self, ticket):
        return self.write("close", {"ticket": str(ticket)})

    def modify(self, ticket, sl, tp):
        return self.write("modify", {"ticket": str(ticket), "sl": sl, "tp": tp})

    def close_connection(self):
        self.client.close()
