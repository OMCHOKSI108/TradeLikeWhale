import json

import httpx

from backend.brokers.delta.broker import DeltaBroker


def test_delta_open_orders_reads_active_orders_with_authentication():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={"success": True, "result": [{"id": 987, "state": "open"}]},
        )

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )

    assert broker.open_orders() == [{"id": 987, "state": "open"}]
    assert seen[0].method == "GET"
    assert seen[0].url.path == "/v2/orders"
    assert seen[0].headers["api-key"] == "key"


def test_delta_place_bracket_uses_documented_nested_payload():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v2/products/BTCUSD":
            return httpx.Response(
                200,
                json={"success": True, "result": {"id": 27, "symbol": "BTCUSD"}},
            )
        return httpx.Response(200, json={"success": True, "result": {}})

    broker = DeltaBroker("https://api.india.delta.exchange", "key", "secret", "account")
    broker.client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.india.delta.exchange"
    )

    broker.place_bracket(
        "BTCUSD",
        stop_loss=56000,
        take_profit=64000,
        stop_loss_limit=55900,
        take_profit_limit=63900,
    )

    request = seen[-1]
    assert request.method == "POST"
    assert request.url.path == "/v2/orders/bracket"
    assert json.loads(request.content) == {
        "product_id": 27,
        "product_symbol": "BTCUSD",
        "stop_loss_order": {
            "order_type": "limit_order",
            "stop_price": "56000",
            "limit_price": "55900",
        },
        "take_profit_order": {
            "order_type": "limit_order",
            "stop_price": "64000",
            "limit_price": "63900",
        },
        "bracket_stop_trigger_method": "mark_price",
    }
