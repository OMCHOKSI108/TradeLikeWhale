"""Connection and account identity checks for the MT5 gateway."""

import os
from typing import Any

from integrations.mt5.gateway.session import terminal


def _expected_account() -> str:
    return os.environ.get("MT5_ACCOUNT_ID", "").strip()


def _expected_server() -> str:
    return os.environ.get("MT5_SERVER", "").strip()


def verify_connection() -> dict[str, Any]:
    mt5 = terminal()
    terminal_info = mt5.terminal_info()
    account = mt5.account_info()
    if terminal_info is None:
        raise RuntimeError("MT5 terminal information is unavailable")
    if account is None:
        raise RuntimeError("MT5 account information is unavailable")

    expected_account = _expected_account()
    expected_server = _expected_server()
    actual_account = str(account.login)
    actual_server = str(account.server)
    if not expected_account or actual_account != expected_account:
        raise RuntimeError("MT5 account identity does not match configured account")
    if not expected_server or actual_server != expected_server:
        raise RuntimeError("MT5 server identity does not match configured server")

    # MetaTrader5 constants define DEMO as 0, CONTEST as 1, and REAL as 2.
    trade_mode = getattr(account, "trade_mode", None)
    if trade_mode != 0:
        raise RuntimeError("MT5 account is not verified as DEMO")
    if not getattr(account, "currency", ""):
        raise RuntimeError("MT5 account currency is unavailable")

    return {
        "verified": True,
        "terminal_running": True,
        "bridge_operational": True,
        "login": actual_account,
        "server": actual_server,
        "trade_mode": "DEMO",
        "balance": float(account.balance),
        "equity": float(account.equity),
        "currency": str(account.currency),
        "trade_allowed": bool(getattr(terminal_info, "trade_allowed", False)),
    }
