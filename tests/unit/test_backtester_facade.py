from pathlib import Path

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


def test_backtester_execution_owns_position_sizing_helpers():
    source = Path("backtester/execution.py").read_text()
    assert "research.backtesting.workflow.sizing" not in source
    from backtester.sizing import fixed_volume, risk_volume, stop_distance

    assert fixed_volume(0.019, step=0.01, minimum=0.01, maximum=100) == 0.01
    assert risk_volume(10000, 0.01, 100, 1, step=0.01, minimum=0.01, maximum=100) == 1.0
    assert stop_distance(2.0, 1.5) == 3.0


def test_backtester_engine_owns_simulation_records():
    source = Path("backtester/engine.py").read_text()
    assert "research.backtesting.workflow.models" not in source
    from backtester.models import Position, Trade

    assert Position.__module__ == "backtester.models"
    assert Trade.__module__ == "backtester.models"


def test_backtester_engine_owns_metrics():
    source = Path("backtester/engine.py").read_text()
    assert "research.backtesting.workflow.metrics" not in source
    from backtester.metrics import periods_per_year

    assert periods_per_year("1hr", "fx") == 252.0 * 24


def test_simulator_cost_and_funding_mechanics_live_in_backtester():
    source = Path("research/backtesting/workflow/account.py").read_text()
    assert "research.backtesting.workflow.fills" not in source
    assert "research.backtesting.workflow.funding" not in source
    from backtester.cost_model import CostModel
    from backtester.funding import accrue

    assert CostModel.__module__ == "backtester.cost_model"
    assert accrue.__module__ == "backtester.funding"


def test_backtester_engine_owns_simulator_accounting():
    source = Path("backtester/engine.py").read_text()
    assert "research.backtesting.workflow.account" not in source
    from backtester.account import Simulator

    assert Simulator.__module__ == "backtester.account"


def test_research_worker_dispatches_strategy_backtests_to_backtester():
    source = Path("apps/worker/research/jobs.py").read_text()
    assert "research.backtesting.workflow.job" not in source
    from backtester.job import run_job

    assert run_job.__module__ == "backtester.job"
