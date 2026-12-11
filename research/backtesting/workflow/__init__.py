"""Historical backtesting workflow with lazy compatibility exports."""

from typing import Any

__all__ = [
    "BacktestConfig",
    "BacktestResult",
    "DataUnavailable",
    "build_report",
    "config_from_mapping",
    "load_history",
    "run",
    "write_reports",
]


def __getattr__(name: str) -> Any:
    if name in {"BacktestConfig", "config_from_mapping"}:
        from research.backtesting.workflow.config import BacktestConfig, config_from_mapping

        return {"BacktestConfig": BacktestConfig, "config_from_mapping": config_from_mapping}[name]
    if name in {"DataUnavailable", "load_history"}:
        from research.backtesting.workflow.data import DataUnavailable, load_history

        return {"DataUnavailable": DataUnavailable, "load_history": load_history}[name]
    if name in {"BacktestResult", "run"}:
        from research.backtesting.workflow.engine import BacktestResult, run

        return {"BacktestResult": BacktestResult, "run": run}[name]
    if name in {"build_report", "write_reports"}:
        from research.backtesting.workflow.report import build_report, write_reports

        return {"build_report": build_report, "write_reports": write_reports}[name]
    raise AttributeError(name)
