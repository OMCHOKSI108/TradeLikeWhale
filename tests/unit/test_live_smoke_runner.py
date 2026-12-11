from decimal import Decimal

import pytest

from backend.brokers.paper.broker import PaperBroker
from backend.core.contracts.trading import OrderIntent, OrderResult
from backend.live_smoke import LiveSmokeResult, run_live_smoke


def _intent() -> OrderIntent:
    return OrderIntent(
        request_id="smoke-1",
        strategy_id="live-smoke",
        symbol="EURUSD",
        action="BUY",
        volume=Decimal("0.01"),
        stop_loss=Decimal("1.0900"),
        take_profit=Decimal("1.1100"),
    )


def _env() -> dict[str, str]:
    return {
        "LIVE_SMOKE": "true",
        "LIVE_TRADING_ALLOWED": "true",
        "LIVE_SMOKE_MAX_BALANCE": "10",
    }


def test_live_smoke_runs_gated_order_lifecycle_with_paper_broker():
    broker = PaperBroker(balance=10.0)
    broker.quote("EURUSD", bid=1.0999, ask=1.1000)

    result = run_live_smoke(broker, _env(), _intent())

    assert isinstance(result, LiveSmokeResult)
    assert result.account_id == "paper"
    assert result.symbol == "EURUSD"
    assert result.submitted.status == "accepted"
    assert result.modified.status == "accepted"
    assert result.closed.status == "accepted"
    assert result.reconciled.status == "accepted"
    assert broker.positions() == []


def test_live_smoke_reconciles_unknown_submission_and_never_retries():
    class UnknownBroker(PaperBroker):
        def __init__(self):
            super().__init__(balance=10.0)
            self.submit_calls = 0
            self.reconcile_calls = 0

        def submit(self, intent):
            self.submit_calls += 1
            return OrderResult(intent.request_id, "unknown")

        def reconcile(self, request_id):
            self.reconcile_calls += 1
            return OrderResult(request_id, "unknown")

    broker = UnknownBroker()
    broker.quote("EURUSD", bid=1.0999, ask=1.1000)

    with pytest.raises(RuntimeError, match="unknown submission"):
        run_live_smoke(broker, _env(), _intent())

    assert broker.submit_calls == 1
    assert broker.reconcile_calls == 1
