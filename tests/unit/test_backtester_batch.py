import json

from backtester.batch import compatibility_parity, render_summary, write_summary


def test_null_compatibility_artifacts_are_not_applicable_for_parity():
    result = compatibility_parity("EnsembleBestStrategy")

    assert result == {
        "verdict": "N/A",
        "reason": "No authoritative Pine or MQL5 source declared",
    }


def test_strategy_with_mql5_source_warns_until_export_is_supplied():
    result = compatibility_parity("TrendlineBreakTrendVol")

    assert result == {"verdict": "WARN", "reason": "MT5 export not supplied"}


def test_summary_is_deterministic_and_flags_missing_mt5_parity():
    reports = [
        {
            "symbol": "XAUUSD",
            "timeframe": "30min",
            "metrics": {"net_profit": 20.0, "total_trades": 4},
            "parity": {"verdict": "WARN", "reason": "MT5 export not supplied"},
            "markdown": "XAUUSD_30min.md",
        },
        {
            "symbol": "XAUUSD",
            "timeframe": "15min",
            "metrics": {"net_profit": 10.0, "total_trades": 2},
            "parity": {"verdict": "PASS"},
            "markdown": "XAUUSD_15min.md",
        },
    ]

    output = render_summary("TrendlineBreakTrendVol", reports)

    assert "# Backtest summary: TrendlineBreakTrendVol" in output
    assert "[XAUUSD_15min](XAUUSD_15min.md)" in output
    assert "| XAUUSD | 30min | 20.0 | 4 | WARN |" in output
    assert "Best timeframe by symbol" in output
    assert "XAUUSD | 30min" in output


def test_summary_sorts_rows_by_symbol_and_timeframe():
    reports = [
        {"symbol": "GBPUSD", "timeframe": "15min", "metrics": {}, "parity": {}, "markdown": "b"},
        {"symbol": "EURUSD", "timeframe": "1hr", "metrics": {}, "parity": {}, "markdown": "a"},
    ]
    output = render_summary("Demo", reports)
    assert output.index("EURUSD") < output.index("GBPUSD")


def test_run_manifest_records_engine_identity_and_input_hashes(tmp_path):
    dataset = tmp_path / "EURUSD.csv"
    dataset.write_text("time_utc,open,high,low,close,volume,spread\n")
    reports = [
        {
            "strategy": "Demo",
            "symbol": "EURUSD",
            "timeframe": "15min",
            "config": {"symbol": "EURUSD", "timeframe": "15min"},
            "parameters": {"rr": 2.0},
            "data": {"path": str(dataset)},
            "assumptions": {},
            "metrics": {},
            "parity": {"verdict": "WARN"},
            "markdown": "EURUSD_15min.md",
        }
    ]

    paths = write_summary(tmp_path / "run", "Demo", reports, {"run_id": "test-run"})
    manifest = json.loads((tmp_path / "run" / "run.json").read_text())

    assert paths["manifest"].endswith("run.json")
    assert manifest["engine_version"] == "2.0.0"
    assert manifest["git_commit"]
    assert manifest["runs"][0]["config_hash"].startswith("sha256:")
    assert manifest["runs"][0]["dataset"]["sha256"].startswith("sha256:")
