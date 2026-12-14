"""Tests for appending backtest stats to strategy.md after execution."""

from pathlib import Path

import pandas as pd

from backend.tests.unit.backtest_support import PARAMS, make_frame
from backtester.advanced import AdvancedConfig, run_advanced
from backtester.simple.runner import RunRequest, run_simple


def _setup_strategy_md(output_root: Path, strategy: str, header: str) -> Path:
    path = output_root / strategy / "strategy.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header)
    return path


def test_simple_and_advanced_append_and_update_strategy_md_stats(tmp_path):
    frame = make_frame(n=300, seed=31)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="6h", tz="UTC")
    csv_path = tmp_path / "XAUUSD.csv"
    frame.to_csv(csv_path, index=False)

    out_root = tmp_path / "strategies"
    header = "# TrendlineBreakTrendVol\n\n## Execution\n\nExisting notes.\n"
    md_path = _setup_strategy_md(out_root, "TrendlineBreakTrendVol", header)

    run_simple(
        RunRequest(
            strategy="TrendlineBreakTrendVol",
            symbol="XAUUSD",
            timeframe="15min",
            broker="mt5",
            sizing="fixed",
            lot=0.01,
            output=str(out_root),
            csv=str(csv_path),
        )
    )
    run_advanced(
        symbol="XAUUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="TrendlineBreakTrendVol",
            broker="delta",
            initial_balance=1000.0,
            monthly_reset_balance=1000.0,
            risk_percent=1.0,
            max_loss_per_trade=50.0,
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(out_root),
    )
    # Re-running the same advanced tuple updates in place rather than duplicating rows.
    run_advanced(
        symbol="XAUUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="TrendlineBreakTrendVol",
            broker="delta",
            initial_balance=1000.0,
            monthly_reset_balance=1000.0,
            risk_percent=1.0,
            max_loss_per_trade=50.0,
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(out_root),
    )

    content = md_path.read_text()
    assert content.startswith(header)
    assert "## Backtest Stats" in content
    assert "| simple | XAUUSD | 15min | mt5 |" in content
    assert "| advanced | XAUUSD | 15min | delta |" in content
    assert content.count("| advanced | XAUUSD | 15min | delta |") == 1
    assert "trendlinebreaktrendvol_xauusd_15min_simple.csv" in content
    assert "trendlinebreaktrendvol_xauusd_15min_advanced.csv" in content


def test_appending_works_with_ensemble_strategy_and_skips_missing_md(tmp_path):
    frame = make_frame(n=300, seed=33)
    frame["ts"] = pd.date_range("2025-01-01", periods=len(frame), freq="6h", tz="UTC")
    csv_path = tmp_path / "USDJPY.csv"
    frame.to_csv(csv_path, index=False)

    out_root = tmp_path / "out_no_md"
    run_advanced(
        symbol="USDJPY",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="EnsembleBestStrategy",
            broker="mt5",
            initial_balance=1000.0,
            monthly_reset_balance=1000.0,
            risk_percent=1.0,
            max_loss_per_trade=50.0,
            parameters=dict(PARAMS),
            csv=str(csv_path),
        ),
        data_dir=str(tmp_path),
        output=str(out_root),
    )
    assert not (out_root / "EnsembleBestStrategy" / "strategy.md").exists()
