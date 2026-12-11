from core.strategies.registry import load as legacy_load
from core.strategies.registry import names as legacy_names
from strategies.registry import load, names


def test_target_strategy_registry_preserves_existing_bundle_contract():
    assert names() == legacy_names()
    for strategy_name in names():
        assert load(strategy_name) == legacy_load(strategy_name)
