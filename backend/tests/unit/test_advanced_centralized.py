"""Tests for strategy-agnostic centralized execution in backtester.advanced."""

import csv
import json

import pandas as pd
import pytest

from backend.tests.unit.backtest_support import PARAMS, make_frame
from backtester.advanced import AdvancedConfig, run_advanced
from backtester.advanced.cli import main as advanced_cli


def _write_csv(path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)


@pytest.mark.parametrize("strategy", ["EnsembleBestStrategy", "TrendlineBreakTrendVol"])
def test_advanced_runs_any_registered_strategy_without_hardcoding(tmp_path, strategy):
    frame = make_frame(n=480, seed=17)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="4h", tz="UTC")
    csv_path = tmp_path / "mt5" / "XAUUSD" / "15min.csv"
    _write_csv(csv_path, frame)
    config = AdvancedConfig(
        strategy=strategy,
        broker="mt5",
        initial_balance=1000.0,
        monthly_reset_balance=1000.0,
        risk_percent=1.0,
        max_loss_per_trade=50.0,
        parameters=dict(PARAMS) if strategy == "EnsembleBestStrategy" else None,
        csv=str(csv_path),
    )
    directory, summary = run_advanced(
        symbol="XAUUSD",
        timeframe="15min",
        config=config,
        data_dir=str(tmp_path),
        output=str(tmp_path / "out"),
    )
    assert directory.parent == tmp_path / "out" / strategy / "trades"
    assert summary["strategy"] == strategy
    assert summary["broker"] == "mt5"
    assert summary["months"] >= 2
    manifest = json.loads((directory / "run_manifest.json").read_text())
    assert manifest["strategy"] == strategy
    assert (
        tmp_path / "out" / strategy / "trades" / f"{strategy.lower()}_xauusd_15min_advanced.csv"
    ).is_file()


def test_advanced_populates_drawdown_in_monthly_equity_csv(tmp_path):
    frame = make_frame(n=300, seed=19)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="6h", tz="UTC")
    csv_path = tmp_path / "delta" / "BTCUSD" / "15min.csv"
    _write_csv(csv_path, frame)
    directory, _ = run_advanced(
        symbol="BTCUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="TrendFollowerDCA",
            broker="delta",
            initial_balance=500.0,
            monthly_reset_balance=500.0,
            risk_percent=2.0,
            max_loss_per_trade=25.0,
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(tmp_path / "out"),
    )
    with (directory / "monthly_equity.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    assert rows and all(row["drawdown"] != "" for row in rows)


def test_advanced_supports_both_broker_profiles(tmp_path):
    frame = make_frame(n=320, seed=21)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="6h", tz="UTC")
    csv_path = tmp_path / "XAUUSD.csv"
    _write_csv(csv_path, frame)
    directory, summary = run_advanced(
        symbol="XAUUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="TrendlineBreakTrendVol",
            broker="both",
            initial_balance=1000.0,
            monthly_reset_balance=1000.0,
            risk_percent=1.0,
            max_loss_per_trade=50.0,
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(tmp_path / "out"),
    )
    assert set(summary["regimes"]) == {"mt5", "delta"}
    for profile in ("mt5", "delta"):
        assert (directory / f"trades_XAUUSD_15min_{profile}_advanced.csv").is_file()
        assert (directory / f"monthly_performance_{profile}.csv").is_file()


def test_advanced_cli_accepts_strategy_list_params_and_runs(tmp_path, capsys):
    assert (
        advanced_cli(["--strategy", "EnsembleBestStrategy", "--symbol", "USDJPY", "--list-params"])
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["strategy"] == "EnsembleBestStrategy" and "ema_fast" in payload["parameters"]

    frame = make_frame(n=480, seed=23)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="4h", tz="UTC")
    csv_path = tmp_path / "USDJPY.csv"
    _write_csv(csv_path, frame)
    rc = advanced_cli(
        [
            "--strategy",
            "OptimizedUSDBest",
            "--symbol",
            "USDJPY",
            "--timeframe",
            "15min",
            "--broker",
            "mt5",
            "--csv",
            str(csv_path),
            "--initial-balance",
            "1000",
            "--risk-percent",
            "1.0",
            "--max-loss-per-trade",
            "50",
            "--output",
            str(tmp_path / "cli_out"),
        ]
    )
    assert rc == 0
    assert (
        tmp_path
        / "cli_out"
        / "OptimizedUSDBest"
        / "trades"
        / "optimizedusdbest_usdjpy_15min_advanced.csv"
    ).is_file()


def test_hyperparameter_initial_balance_resolves_in_simple_and_advanced_cli():
    from backend.core.strategies.parameters import validate_parameters
    from backtester.advanced.cli import _resolve_balances, build_parser
    from backtester.simple.strategy_cli import _resolve_initial_balance

    validate_parameters({"initial_balance": 250.0, "monthly_reset_balance": 100.0})
    assert _resolve_initial_balance("Luxalgo", "XAUTUSD", "5min", None, {"initial_balance": 250}) == 250.0
    assert _resolve_initial_balance("Luxalgo", "XAUTUSD", "5min", 500.0, {"initial_balance": 250}) == 500.0

    args = build_parser().parse_args(["--strategy", "Luxalgo", "--symbol", "XAUTUSD"])
    assert _resolve_balances(args, {"initial_balance": 300}) == (300.0, 300.0)
    assert _resolve_balances(args, {"initial_balance": 300, "monthly_reset_balance": 150}) == (300.0, 150.0)


def test_advanced_runs_expose_monthly_deposits_and_files_in_backtest_api(tmp_path, monkeypatch):
    from backend.services.simple_backtest_service import (
        list_simple_runs,
        simple_detail,
        simple_run_file,
    )

    frame = make_frame(n=480, seed=31)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="4h", tz="UTC")
    csv_path = tmp_path / "XAUTUSD.csv"
    _write_csv(csv_path, frame)
    out_root = tmp_path / "strategies"
    run_advanced(
        symbol="XAUTUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="Luxalgo",
            broker="delta",
            initial_balance=100.0,
            monthly_reset_balance=100.0,
            risk_percent=2.0,
            max_loss_per_trade=5.0,
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(out_root),
    )

    monkeypatch.setenv("STRATEGIES_DIR", str(out_root))
    runs = list_simple_runs()
    assert len(runs) == 1
    run = runs[0]
    assert run["engine"] == "advanced"
    assert run["fee_regime"]["profile"] == "delta"
    detail = simple_detail(run["id"])
    assert detail["summary"]["mode"] == "ADVANCED_MONTHLY_RESET"
    assert detail["summary"]["monthly_reset_balance"] == 100.0
    assert detail["summary"]["monthly"] and "deposit" in detail["summary"]["monthly"][0]
    assert detail["equity"] and "drawdown_pct" in detail["equity"][0]
    assert simple_run_file(run["id"], "trades.csv").name == "trades_XAUTUSD_15min_delta_advanced.csv"
    assert simple_run_file(run["id"], "equity.csv").name == "monthly_equity.csv"

