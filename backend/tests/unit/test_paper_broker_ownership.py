"""The paper adapter belongs to the canonical backend broker boundary."""


def test_paper_broker_is_owned_by_backend_brokers() -> None:
    from backend.brokers.paper.broker import PaperBroker

    assert PaperBroker.__module__ == "backend.brokers.paper.broker"
