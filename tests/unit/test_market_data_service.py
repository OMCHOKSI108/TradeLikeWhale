from backend.services.market_data_service import MarketDataService


def test_market_data_service_searches_worker_symbols_without_http_or_broker_calls():
    service = MarketDataService(
        read_state_fn=lambda key, default=None: {
            "worker": {"symbol_metadata": {"EURUSD": {}, "GOLD.i#": {}}},
            "symbols": ["EURUSD", "GOLD.i#", "BTCUSD#"],
        }.get(key, default)
    )

    assert service.search("gold", 2) == {
        "symbols": ["GOLD.i#"],
        "count": 1,
        "total_available": 1,
        "categories": {"Available": ["GOLD.i#"]},
    }


def test_market_data_service_uses_safe_defaults_when_worker_has_no_symbols():
    service = MarketDataService(read_state_fn=lambda key, default=None: default)

    assert service.search("", 2)["symbols"] == ["EURUSD", "GBPUSD"]


def test_market_data_service_reads_symbols_for_selected_source():
    state = {
        "market_data_source": "delta",
        "symbols:delta": ["BTCUSD", "ETHUSD"],
        "symbols:mt5": ["EURUSD"],
    }
    service = MarketDataService(read_state_fn=lambda key, default=None: state.get(key, default))

    assert service.active_source() == "delta"
    assert service.symbols() == ["BTCUSD", "ETHUSD"]
    assert service.symbols("mt5") == ["EURUSD"]


def test_delta_symbol_discovery_has_no_mt5_fallback_symbols():
    service = MarketDataService(read_state_fn=lambda key, default=None: default)

    assert service.symbols("delta") == []
