"""The canonical backtester owns the historical workflow surface."""

from pathlib import Path


def test_legacy_workflow_package_is_removed() -> None:
    assert not Path("research/backtesting/workflow").exists()


def test_backtester_owns_workflow_metrics() -> None:
    from backtester.metrics import compute_metrics

    assert compute_metrics.__module__ == "backtester.metrics"
