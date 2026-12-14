from pathlib import Path

from backend.core.strategies.registry import load as backend_load
from backend.core.strategies.registry import names as backend_names
from strategies.registry import load, names


def test_backend_strategy_registry_preserves_existing_bundle_contract():
    assert names() == backend_names()
    for strategy_name in names():
        assert load(strategy_name) == backend_load(strategy_name)


def test_legacy_registry_implementation_is_removed() -> None:
    assert not Path("core/strategies/registry.py").exists()
