from pathlib import Path


def test_legacy_luxalgo_bundle_is_explicitly_inventory_tracked():
    inventory = Path("docs/STRATEGY_BUNDLE_INVENTORY.md").read_text()

    assert "LuxAlgoV1" in inventory
    assert "legacy-only" in inventory
    assert "not activated" in inventory
    assert (Path("research/catalog/LuxAlgoV1.mq5")).is_file()
    assert not (Path("strategies/LuxAlgoV1")).exists()


def test_inventory_distinguishes_active_registry_bundles_from_legacy_bundles():
    inventory = Path("docs/STRATEGY_BUNDLE_INVENTORY.md").read_text()

    assert "Active registry bundles (6)" in inventory
    assert "Draft registry bundle (1)" in inventory
    assert "Top-level strategy bundles (7)" in inventory
