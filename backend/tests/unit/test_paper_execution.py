from decimal import Decimal

import pytest

from backend.brokers.paper.broker import PaperBroker
from backend.core.contracts.trading import OrderIntent


def intent(request_id="order-1"):
    return OrderIntent(
        request_id, "ensemble", "EURUSD", "BUY", Decimal("0.01"), Decimal("1.09"), Decimal("1.12")
    )


def test_paper_orders_are_idempotent_and_can_be_closed():
    broker = PaperBroker(balance=10000)
    broker.quote("EURUSD", bid=1.10, ask=1.1002)
    first = broker.submit(intent())
    assert first == broker.submit(intent())
    assert len(broker.positions()) == 1
    assert broker.reconcile("order-1") == first
    broker.close(first.broker_order_id)
    assert broker.positions() == []
    assert broker.history()[0]["profit"] < 0


def test_paper_rejects_orders_without_a_quote():
    broker = PaperBroker()
    assert broker.submit(intent()).status == "rejected"


def test_existing_request_id_cannot_be_reused_for_another_order():
    broker = PaperBroker()
    broker.quote("EURUSD", bid=1.10, ask=1.1002)
    broker.submit(intent())
    with pytest.raises(ValueError):
        broker.submit(
            OrderIntent(
                "order-1",
                "different",
                "EURUSD",
                "SELL",
                Decimal("0.01"),
                Decimal("1.12"),
                Decimal("1.09"),
            )
        )


def test_stop_loss_executes_at_worse_gap_price():
    broker = PaperBroker()
    broker.quote("EURUSD", bid=1.10, ask=1.1002)
    broker.submit(intent())
    broker.quote("EURUSD", bid=1.08, ask=1.0802)
    assert broker.positions() == []
    assert broker.history()[0]["close_price"] == 1.08
