from pathlib import Path


def test_legacy_luxalgo_bundle_is_explicitly_inventory_tracked():
    inventory = Path("docs/STRATEGY_BUNDLE_INVENTORY.md").read_text()

    assert "LuxAlgoV1" in inventory
    assert "legacy-only" in inventory
    assert "not activated" in inventory
    assert (Path("strategies/LuxAlgoV1/TrendlineBreaks_EA.mq5")).is_file()
    assert (Path("strategies/LuxAlgoV1/mql5/strategy_v1.mq5")).resolve().is_file()
    assert (Path("strategies/LuxAlgoV1/pinescript/strategy_v1.pine")).resolve().is_file()


def test_inventory_distinguishes_active_registry_bundles_from_legacy_bundles():
    inventory = Path("docs/STRATEGY_BUNDLE_INVENTORY.md").read_text()

    assert "Active registry bundles (6)" in inventory
    assert "Top-level strategy bundles (7)" in inventory
