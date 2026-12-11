import types

from backend.brokers.mt5.gateway.session import _BridgeModule


def _bridge(module):
    bridge = object.__new__(_BridgeModule)
    bridge._connection = "fake-connection"
    bridge._module = module
    return bridge


def test_order_send_and_order_check_spread_request_dict_as_kwargs():
    """This bridged build silently ignores a single request=<dict> argument
    (binds to nothing, falls back to an empty default request). It only
    reads the fields as individual keyword arguments, so the bridge must
    spread the dict rather than pass it as one "request" kwarg."""
    sent = {}
    module = types.SimpleNamespace(
        order_send=lambda **kwargs: sent.setdefault("order_send", kwargs),
        order_check=lambda **kwargs: sent.setdefault("order_check", kwargs),
        TRADE_ACTION_DEAL=1,
    )
    bridge = _bridge(module)

    request = {"action": 1, "symbol": "BTCUSDm", "volume": 0.01}
    bridge.order_send(request)
    bridge.order_check(request)

    assert sent["order_send"] == request
    assert sent["order_check"] == request


def test_plain_constants_pass_through_unwrapped():
    module = types.SimpleNamespace(TRADE_ACTION_DEAL=1)
    bridge = _bridge(module)

    assert bridge.TRADE_ACTION_DEAL == 1
