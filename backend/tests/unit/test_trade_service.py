from backend.services.trade_service import manual_order_payload


def test_manual_order_payload_adds_a_request_id_without_changing_order_fields():
    order = {
        "symbol": "EURUSD",
        "action": "BUY",
        "volume": 0.01,
        "stop_loss": 1.1,
        "take_profit": 1.2,
    }

    payload = manual_order_payload(order, request_id="request-1")

    assert payload == {**order, "request_id": "request-1"}
    assert order == {
        "symbol": "EURUSD",
        "action": "BUY",
        "volume": 0.01,
        "stop_loss": 1.1,
        "take_profit": 1.2,
    }
