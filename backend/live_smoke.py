"""Safety gate for the explicitly operator-authorized live smoke suite."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from backend.core.contracts.trading import Broker, OrderIntent, OrderResult


def _enabled(env: Mapping[str, str], key: str) -> bool:
    return env.get(key, "false").lower() == "true"


def authorize_live_smoke(env: Mapping[str, str], account_balance: float) -> None:
    """Raise unless every independent live-smoke safety gate is satisfied."""
    if not _enabled(env, "LIVE_SMOKE"):
        raise RuntimeError("live smoke requires the explicit --live flag (LIVE_SMOKE=true)")
    if not _enabled(env, "LIVE_TRADING_ALLOWED"):
        raise RuntimeError("LIVE_TRADING_ALLOWED=true is required for live smoke")
    try:
        ceiling = float(env["LIVE_SMOKE_MAX_BALANCE"])
    except (KeyError, ValueError) as error:
        raise RuntimeError("LIVE_SMOKE_MAX_BALANCE must be configured") from error
    if not math.isfinite(ceiling) or ceiling <= 0:
        raise RuntimeError("LIVE_SMOKE_MAX_BALANCE must be positive and finite")
    if not math.isfinite(account_balance) or account_balance > ceiling:
        raise RuntimeError("account balance exceeds the live-smoke ceiling")


@dataclass(frozen=True, slots=True)
class LiveSmokeResult:
    """Evidence returned after one completely reconciled smoke lifecycle."""

    account_id: str
    symbol: str
    submitted: OrderResult
    modified: OrderResult
    closed: OrderResult
    reconciled: OrderResult


def _accepted(result: OrderResult, operation: str) -> OrderResult:
    if result.status == "accepted":
        return result
    if result.status == "unknown":
        raise RuntimeError(f"unknown {operation} outcome; no retry performed")
    raise RuntimeError(f"{operation} was rejected")


def run_live_smoke(
    broker: Broker,
    env: Mapping[str, str],
    intent: OrderIntent,
) -> LiveSmokeResult:
    """Run one gated minimum-order lifecycle without retrying mutations.

    The caller supplies a broker explicitly. Production callers must provide a
    demo or approved small-account adapter; automated tests use PaperBroker.
    """
    account = broker.account()
    authorize_live_smoke(env, float(account.get("balance", math.nan)))
    if intent.symbol not in broker.symbols():
        raise RuntimeError(f"smoke symbol is unavailable: {intent.symbol}")
    metadata = broker.symbol_info(intent.symbol)
    minimum = Decimal(str(metadata.get("volume_min", 0)))
    maximum = Decimal(str(metadata.get("volume_max", intent.volume)))
    if intent.volume < minimum or intent.volume > maximum:
        raise RuntimeError("smoke order volume is outside broker limits")

    submitted = broker.submit(intent)
    if submitted.status == "unknown":
        reconciled = broker.reconcile(intent.request_id)
        if reconciled.status != "accepted":
            raise RuntimeError(
                "unknown submission outcome after reconciliation; no retry performed"
            )
        submitted = reconciled
    _accepted(submitted, "submission")
    ticket = submitted.broker_order_id
    if not ticket:
        raise RuntimeError("accepted submission did not return an order identifier")
    if not any(str(position.get("ticket")) == ticket for position in broker.positions()):
        raise RuntimeError("accepted order was not visible in positions")

    point = float(metadata.get("point", metadata.get("tick_size", 0)))
    direction = 1 if intent.action == "BUY" else -1
    modified = broker.modify(
        ticket,
        float(intent.stop_loss) + direction * point,
        float(intent.take_profit) - direction * point,
    )
    _accepted(modified, "modify")

    closed = broker.close(ticket)
    _accepted(closed, "close")
    if any(str(position.get("ticket")) == ticket for position in broker.positions()):
        raise RuntimeError("accepted close was not visible in positions")
    reconciled = broker.reconcile(intent.request_id)
    _accepted(reconciled, "final reconciliation")
    return LiveSmokeResult(
        account_id=broker.account_id(),
        symbol=intent.symbol,
        submitted=submitted,
        modified=modified,
        closed=closed,
        reconciled=reconciled,
    )
