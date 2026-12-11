"""Canonical v2 backtesting package with lazy compatibility exports."""

from typing import Any

__all__ = [
    "BacktestConfig",
    "BacktestResult",
    "DataUnavailable",
    "History",
    "build_report",
    "render_markdown",
    "config_from_mapping",
    "load_history",
    "run",
    "write_reports",
    "compare_trades",
    "load_parity_config",
    "load_cost_profile",
    "load_trade_export",
]


def __getattr__(name: str) -> Any:
    if name in {"BacktestConfig", "config_from_mapping"}:
        from backtester.config import BacktestConfig, config_from_mapping

        return {"BacktestConfig": BacktestConfig, "config_from_mapping": config_from_mapping}[name]
    if name in {"DataUnavailable", "History", "load_history"}:
        from backtester.data import DataUnavailable, History, load_history

        return {
            "DataUnavailable": DataUnavailable,
            "History": History,
            "load_history": load_history,
        }[name]
    if name in {"BacktestResult", "run"}:
        from backtester.engine import BacktestResult, run

        return {"BacktestResult": BacktestResult, "run": run}[name]
    if name in {"build_report", "render_markdown", "write_reports"}:
        from backtester.report import build_report, render_markdown, write_reports

        return {
            "build_report": build_report,
            "render_markdown": render_markdown,
            "write_reports": write_reports,
        }[name]
    if name in {"compare_trades", "load_parity_config"}:
        from backtester.parity import compare_trades, load_parity_config

        return {"compare_trades": compare_trades, "load_parity_config": load_parity_config}[name]
    if name == "load_cost_profile":
        from backtester.costs import load_cost_profile

        return load_cost_profile
    if name == "load_trade_export":
        from backtester.parity import load_trade_export

        return load_trade_export
    raise AttributeError(name)
