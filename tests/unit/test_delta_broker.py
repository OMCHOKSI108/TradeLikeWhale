import hashlib
import hmac
import json

import httpx

from core.contracts.trading import OrderIntent
from integrations.delta.broker import DeltaBroker


def test_delta_private_requests_are_signed_and_orders_use_product_ids():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v2/products/BTCUSD":
            return httpx.Response(200, json={"success": True, "result": {
                "id": 27, "symbol": "BTCUSD", "tick_size": "0.5",
                "contract_value": "0.001", "position_size_limit": 1000,
            }})
        return httpx.Response(200, json={"success": True, "result": {
            "id": 987, "state": "open", "product_id": 27,
        }})

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange")
    result = broker.submit(OrderIntent(
        "request-123", "strategy", "BTCUSD", "BUY", 2, 0, 0,
    ))

    assert result.status == "accepted"
    request = seen[-1]
    body = request.content.decode()
    timestamp = request.headers["timestamp"]
    expected = hmac.new(b"secret", ("POST" + timestamp + "/v2/orders" + body).encode(), hashlib.sha256).hexdigest()
    assert request.headers["signature"] == expected
    assert json.loads(body)["product_id"] == 27
    assert json.loads(body)["size"] == 2
