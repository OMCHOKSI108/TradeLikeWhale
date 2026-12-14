"""Target strategy-package template contract."""

from pathlib import Path


def test_strategy_template_contains_all_versioned_strategy_surfaces():
    root = Path("strategies/_template")
    expected = [
        "strategy.yaml",
        "python/strategy_v1.py",
        "pinescript/strategy_v1.pine",
        "mql5/strategy_v1.mq5",
        "changelog.md",
        "backtests/README.md",
    ]
    assert all((root / path).is_file() for path in expected)
