import hashlib
import hmac
import json
from datetime import UTC, datetime

import httpx

from backend.brokers.delta.broker import DeltaBroker
from backend.core.contracts.trading import OrderIntent


def test_delta_private_requests_are_signed_and_orders_use_product_ids():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v2/products/BTCUSD":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {
                        "id": 27,
                        "symbol": "BTCUSD",
                        "tick_size": "0.5",
                        "contract_value": "0.001",
                        "position_size_limit": 1000,
                    },
                },
            )
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "id": 987,
                    "state": "open",
                    "product_id": 27,
                },
            },
        )

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )
    result = broker.submit(
        OrderIntent(
            "request-123",
            "strategy",
            "BTCUSD",
            "BUY",
            2,
            0,
            0,
        )
    )

    assert result.status == "accepted"
    request = seen[-1]
    body = request.content.decode()
    timestamp = request.headers["timestamp"]
    expected = hmac.new(
        b"secret", ("POST" + timestamp + "/v2/orders" + body).encode(), hashlib.sha256
    ).hexdigest()
    assert request.headers["signature"] == expected
    assert json.loads(body)["product_id"] == 27
    assert json.loads(body)["size"] == 2


def test_delta_candles_uses_explicit_utc_millisecond_ranges():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"success": True, "result": []})

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )
    start = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    end = datetime(2026, 12, 11, 10, 30, tzinfo=UTC)

    broker.candles("BTCUSD", "1min", start=start, end=end)

    params = seen[0].url.params
    assert params["resolution"] == "1m"
    assert params["start"] == str(int(start.timestamp() * 1000))
    assert params["end"] == str(int(end.timestamp() * 1000))


def test_delta_modify_resolves_one_open_bracket_order_before_editing():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.method == "GET" and request.url.path == "/v2/products/BTCUSD":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {
                        "id": 27,
                        "symbol": "BTCUSD",
                        "tick_size": "0.5",
                    },
                },
            )
        if request.method == "GET" and request.url.path == "/v2/orders":
            assert request.url.params["product_ids"] == "27"
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": [
                        {
                            "id": 987,
                            "product_id": 27,
                            "product_symbol": "BTCUSD",
                            "bracket_order": True,
                            "state": "open",
                        }
                    ],
                },
            )
        if request.method == "PUT" and request.url.path == "/v2/orders/bracket":
            return httpx.Response(200, json={"success": True, "result": {}})
        raise AssertionError(f"unexpected request: {request.method} {request.url}")

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )
    broker.modify("27", 56000.0, 64000.0)

    request = seen[-1]
    assert request.method == "PUT"
    assert json.loads(request.content) == {
        "id": 987,
        "product_id": 27,
        "product_symbol": "BTCUSD",
        "bracket_stop_loss_price": "56000.0",
        "bracket_take_profit_price": "64000.0",
        "bracket_stop_trigger_method": "last_traded_price",
    }


def test_delta_modify_rejects_ambiguous_bracket_mapping():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path == "/v2/products/BTCUSD":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {
                        "id": 27,
                        "symbol": "BTCUSD",
                        "tick_size": "0.5",
                    },
                },
            )
        if request.method == "GET" and request.url.path == "/v2/orders":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": [
                        {"id": 987, "product_id": 27, "bracket_order": True, "state": "open"},
                        {"id": 988, "product_id": 27, "bracket_order": True, "state": "open"},
                    ],
                },
            )
        raise AssertionError(f"unexpected request: {request.method} {request.url}")

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )

    import pytest

    with pytest.raises(RuntimeError, match="ambiguous"):
        broker.modify("27", 56000.0, None)
