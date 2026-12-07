"""Only this package may load the Windows-only terminal SDK."""

import os
import threading

lock = threading.RLock()
MAGIC = 999888
_terminal = None


class _BridgeModule:
    """Proxy the MetaTrader5 module exposed by mt5linux's RPyC server."""

    def __init__(self, host: str, port: int):
        import rpyc

        self._connection = rpyc.classic.connect(host, port)
        self._connection._config["sync_request_timeout"] = 15
        self._module = self._connection.modules.MetaTrader5

    def __getattr__(self, name):
        return getattr(self._module, name)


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
