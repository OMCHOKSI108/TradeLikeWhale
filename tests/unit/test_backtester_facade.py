from backtester import BacktestConfig, BacktestResult, History, build_report, run
from research.backtesting.workflow.engine import (
    BacktestResult as LegacyBacktestResult,
)
from research.backtesting.workflow.engine import run as legacy_run


def test_backtester_exports_the_existing_workflow_without_duplicate_engine_logic():
    assert run is legacy_run
    assert BacktestResult is LegacyBacktestResult
    assert BacktestResult.__module__ == "backtester.engine"
    assert BacktestConfig.__module__ == "backtester.config"
    assert History.__module__ == "backtester.data"
    assert build_report.__module__ == "backtester.report"
