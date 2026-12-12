from types import SimpleNamespace

from backend.brokers.mt5.gateway.main import create_app
from backend.brokers.mt5.gateway.streaming_http import stream_symbols, stream_token


def test_stream_token_accepts_query_or_bearer_credentials():
    assert stream_token(SimpleNamespace(query_params={"token": "query"}, headers={})) == "query"
    assert (
        stream_token(SimpleNamespace(query_params={}, headers={"authorization": "Bearer header"}))
        == "header"
    )


def test_stream_symbols_normalizes_and_discards_invalid_values():
    assert stream_symbols({"symbols": [" EURUSD ", "BTCUSD", "", 12, None]}) == {
        "EURUSD",
        "BTCUSD",
    }


def test_stream_symbols_defaults_to_empty_set():
    assert stream_symbols({"action": "subscribe"}) == set()


def test_gateway_registers_authenticated_stream_metrics_route():
    paths = create_app().openapi()["paths"]

    assert "/v1/stream/metrics" in paths
