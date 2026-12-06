"""Only this package may load the Windows-only terminal SDK."""

import os
import threading

lock = threading.RLock()
MAGIC = 999888
_terminal = None


def terminal():
    global _terminal
    if _terminal is None:
        import MetaTrader5 as mt5

        kwargs = {
            "login": int(os.environ["MT5_LOGIN"]),
            "password": os.environ["MT5_PASSWORD"],
            "server": os.environ["MT5_SERVER"],
        }
        if os.getenv("MT5_PATH"):
            kwargs["path"] = os.environ["MT5_PATH"]
        if not mt5.initialize(**kwargs):
            raise RuntimeError("MT5 initialization failed")
        _terminal = mt5
    info = _terminal.account_info()
    if info is None or str(info.login) != os.environ["MT5_ACCOUNT_ID"]:
        raise RuntimeError("Unexpected or disconnected MT5 account")
    return _terminal
