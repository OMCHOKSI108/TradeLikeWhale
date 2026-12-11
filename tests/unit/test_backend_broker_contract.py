from backend.brokers.base import Broker, OrderIntent, OrderResult, normalize_order_result
from backend.brokers.delta.broker import DeltaBroker
from backend.brokers.mt5.client.broker import GatewayBroker
from backend.brokers.paper.broker import PaperBroker
from backend.brokers.paper.market_data import PaperMarketData
from core.contracts.trading import Broker as LegacyBroker
from core.contracts.trading import OrderIntent as LegacyOrderIntent
from core.contracts.trading import OrderResult as LegacyOrderResult


def test_backend_broker_contract_preserves_existing_order_models():
    assert Broker is LegacyBroker
    assert OrderIntent is LegacyOrderIntent
    assert OrderResult is LegacyOrderResult


def test_broker_adapters_expose_the_v2_neutral_operations():
    adapters = (
        PaperBroker(),
        GatewayBroker("http://gateway", "token"),
    )
    assert all(isinstance(adapter, Broker) for adapter in adapters)
    assert isinstance(DeltaBroker.__new__(DeltaBroker), Broker)
    for adapter in adapters:
        assert adapter.name in {"paper", "mt5"}
        assert callable(adapter.account)
        assert callable(adapter.symbol_info)
        assert callable(adapter.place)
        assert callable(adapter.modify)
        assert callable(adapter.close)
        assert callable(adapter.positions)


def test_paper_broker_keeps_market_data_surface_in_dedicated_mixin():
    assert issubclass(PaperBroker, PaperMarketData)
    broker = PaperBroker()
    assert broker.symbols()
    assert broker.metadata("EURUSD")["digits"] == 5


def test_order_result_normalization_maps_broker_payloads_to_safe_states():
    assert normalize_order_result("req-1", {"state": "filled", "id": 17}) == OrderResult(
        "req-1", "accepted", "17"
    )
    assert normalize_order_result("req-2", {"status": "cancelled"}) == OrderResult(
        "req-2", "rejected"
    )
    assert normalize_order_result("req-3", {"state": "processing", "id": 19}) == OrderResult(
        "req-3", "unknown", "19"
    )


def test_paper_mutations_return_normalized_order_results():
    broker = PaperBroker(
        state={
            "balance": 10000,
            "positions": {
                "7": {
                    "ticket": 7,
                    "symbol": "EURUSD",
                    "type": "BUY",
                    "volume": 0.01,
                    "price": 1.1,
                    "open_price": 1.1,
                    "sl": 1.0,
                    "tp": 1.2,
                    "profit": 0.0,
                    "strategy": "test",
                    "time": "2025-01-01T00:00:00+00:00",
                }
            },
            "history": [],
            "requests": {},
            "quotes": {"EURUSD": {"bid": 1.1, "ask": 1.1001}},
        }
    )
    assert broker.modify("7", 1.05, 1.15) == OrderResult("7", "accepted", "7")
    assert broker.close("7") == OrderResult("7", "accepted", "7")
    assert broker.close("missing") == OrderResult("missing", "rejected")
