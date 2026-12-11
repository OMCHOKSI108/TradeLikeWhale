"""Connection and account identity checks for the MT5 gateway."""

import os
from typing import Any

from backend.brokers.mt5.gateway.session import terminal

# MetaTrader5 constants define DEMO as 0, CONTEST as 1, and REAL as 2.
DEMO, CONTEST, REAL = 0, 1, 2
TRADE_MODES = {DEMO: "DEMO", CONTEST: "CONTEST", REAL: "REAL"}


def live_enabled() -> bool:
    """Infra-level kill switch, independent of the dashboard configuration."""
    return os.getenv("ALLOW_LIVE_TRADING", "false").lower() == "true"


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

    raw_mode = getattr(account, "trade_mode", None)
    if raw_mode not in TRADE_MODES:
        raise RuntimeError("MT5 account trade mode is unknown")
    if raw_mode == CONTEST:
        raise RuntimeError("MT5 contest accounts are not supported")
    if raw_mode == REAL and not live_enabled():
        raise PermissionError(
            "Real-account trading is disabled; set ALLOW_LIVE_TRADING=true on the gateway host"
        )
    if not getattr(account, "currency", ""):
        raise RuntimeError("MT5 account currency is unavailable")

    return {
        "verified": True,
        "terminal_running": True,
        "bridge_operational": True,
        "login": actual_account,
        "server": actual_server,
        "trade_mode": TRADE_MODES[raw_mode],
        "live_trading_enabled": live_enabled(),
        "balance": float(account.balance),
        "equity": float(account.equity),
        "currency": str(account.currency),
        "trade_allowed": bool(getattr(terminal_info, "trade_allowed", False)),
    }
