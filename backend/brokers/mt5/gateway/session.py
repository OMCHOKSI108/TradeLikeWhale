"""Only this package may load the Windows-only terminal SDK."""

import os
import threading
from datetime import datetime

lock = threading.RLock()
MAGIC = 999888
_terminal = None


def _epoch(value):
    """Return integer epoch seconds for datetimes; leave other values alone."""
    return int(value.timestamp()) if isinstance(value, datetime) else value


class _BridgeModule:
    """Proxy the MetaTrader5 module exposed by mt5linux's RPyC server."""

    # This bridged build's order_send/order_check silently ignore a single
    # request=<dict> argument: it binds to nothing, so the call proceeds
    # with an empty default request and returns retcode=10013 "Invalid
    # request" no matter what the dict contains. It only reads the request
    # fields as individual keyword arguments, so spread the dict here.
    _REQUEST_DICT_CALLS = {"order_send", "order_check"}

    # The bridged build returns (-2, 'Invalid arguments') for datetime
    # bounds; it only accepts integer epoch seconds. copy_rates_from_pos
    # already passes integers, which is why unreferenced history reads work.
    _EPOCH_ARG_CALLS = {"copy_rates_range", "copy_rates_from"}

    def __init__(self, host: str, port: int):
        import rpyc

        self._connection = rpyc.classic.connect(host, port)
        self._connection._config["sync_request_timeout"] = 15
        self._module = self._connection.modules.MetaTrader5

    def __getattr__(self, name):
        attr = getattr(self._module, name)
        if name in self._REQUEST_DICT_CALLS:

            def call_request(request):
                return attr(**request)

            return call_request
        if name in self._EPOCH_ARG_CALLS:

            def call_epoch(*args, **kwargs):
                return attr(
                    *(_epoch(value) for value in args),
                    **{key: _epoch(value) for key, value in kwargs.items()},
                )

            return call_epoch
        return attr


def terminal():
    global _terminal
    if _terminal is None:
        kwargs = {
            "login": int(os.environ["MT5_LOGIN"]),
            "password": os.environ["MT5_PASSWORD"],
            "server": os.environ["MT5_SERVER"],
        }
        bridge_host = os.getenv("MT5_BRIDGE_HOST")
        if bridge_host:
            _terminal = _BridgeModule(bridge_host, int(os.getenv("MT5_BRIDGE_PORT", "18812")))
        else:
            import MetaTrader5

            _terminal = MetaTrader5
            if os.getenv("MT5_PATH"):
                kwargs["path"] = os.environ["MT5_PATH"]
        if not _terminal.initialize(**kwargs):
            raise RuntimeError("MT5 initialization failed")
    info = _terminal.account_info()
    if info is None or str(info.login) != os.environ["MT5_ACCOUNT_ID"]:
        raise RuntimeError("Unexpected or disconnected MT5 account")
    return _terminal
