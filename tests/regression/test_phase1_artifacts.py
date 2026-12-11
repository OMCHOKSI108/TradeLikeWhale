from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_retired_trade_launcher_is_not_part_of_the_runtime():
    assert not (ROOT / "trade.py").exists()


def test_v2_product_plan_has_the_canonical_documentation_path():
    assert (ROOT / "docs/V2_PRODUCT_PLAN.md").is_file()
    assert not (ROOT / "TradeLikeWhale v2 — Final Product Plan.md").exists()
    tracker = (ROOT / "docs/V2_MIGRATION_TRACKER.md").read_text()
    assert "Source of truth: `docs/V2_PRODUCT_PLAN.md`" in tracker
