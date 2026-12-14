"""Tests for Delta Exchange CSV selection, fill-based fees, and report breakdowns."""

import json

import pandas as pd
import pytest

from backend.tests.unit.backtest_support import PARAMS, make_frame
from backtester.advanced import AdvancedConfig, run_advanced
from backtester.simple.costs import regimes
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings
from backtester.simple.runner import RunRequest
from backtester.simple.runner import run_simple as run_simple_bundle


def _write_csv(path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)


def test_both_brokers_use_their_own_csv_files_when_delta_data_exists(tmp_path):
    mt5_frame = make_frame(n=260, seed=5)
    mt5_frame["ts"] = pd.date_range("2025-01-01", periods=len(mt5_frame), freq="4h", tz="UTC")
    delta_frame = make_frame(n=260, seed=9)
    delta_frame["ts"] = pd.date_range("2026-01-01", periods=len(delta_frame), freq="4h", tz="UTC")

    mt5_csv = tmp_path / "mt5" / "history_2016_2026" / "BTCUSD" / "15min.csv"
    delta_csv = tmp_path / "delta" / "BTCUSD" / "15min.csv"
    _write_csv(mt5_csv, mt5_frame)
    _write_csv(delta_csv, delta_frame)

    outcome = run_simple_bundle(
        RunRequest(
            strategy="EnsembleBestStrategy",
            symbol="BTCUSD",
            timeframe="15min",
            broker="both",
            sizing="fixed",
            lot=1.0,
            data_dir=str(tmp_path),
            output=str(tmp_path / "simple_out"),
            parameters=dict(PARAMS),
        )
    )
    by_profile = {b["profile"]: b for b in outcome.blocks}
    assert by_profile["mt5"]["data"]["source"] == "mt5_history_2016_2026"
    assert by_profile["delta"]["data"]["source"] == "delta"
    assert by_profile["delta"]["data"]["path"] == str(delta_csv.resolve())
    simple_md = (outcome.directory / "report.md").read_text()
    assert "0.0500%/side + 18.0% GST" in simple_md
    assert "0.1180% of notional" in simple_md

    adv_dir, adv_summary = run_advanced(
        symbol="BTCUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="EnsembleBestStrategy",
            broker="both",
            initial_balance=1000.0,
            monthly_reset_balance=1000.0,
            risk_percent=1.0,
            max_loss_per_trade=50.0,
            parameters=dict(PARAMS),
        ),
        data_dir=str(tmp_path),
        output=str(tmp_path / "adv_out"),
    )
    manifest = json.loads((adv_dir / "run_manifest.json").read_text())
    assert manifest["data_by_regime"]["mt5"]["source"] == "mt5_history_2016_2026"
    assert manifest["data_by_regime"]["delta"]["source"] == "delta"
    assert set(adv_summary["regimes"]) == {"mt5", "delta"}


def test_xauusd_with_delta_broker_uses_delta_xautusd_csv_and_contract(tmp_path):
    mt5_frame = make_frame(n=260, seed=11)
    delta_frame = make_frame(n=260, seed=12)
    delta_frame["ts"] = pd.date_range("2026-04-01", periods=len(delta_frame), freq="4h", tz="UTC")
    _write_csv(tmp_path / "mt5" / "history_2016_2026" / "XAUUSD" / "15min.csv", mt5_frame)
    delta_csv = tmp_path / "delta" / "XAUTUSD" / "15min.csv"
    _write_csv(delta_csv, delta_frame)

    adv_dir, summary = run_advanced(
        symbol="XAUUSD",
        timeframe="15min",
        config=AdvancedConfig(
            strategy="TrendlineBreakTrendVol",
            broker="delta",
            initial_balance=100.0,
            monthly_reset_balance=100.0,
            risk_percent=5.0,
            max_loss_per_trade=5.0,
        ),
        data_dir=str(tmp_path),
        output=str(tmp_path / "out"),
    )
    manifest = json.loads((adv_dir / "run_manifest.json").read_text())
    assert manifest["data"]["source"] == "delta"
    assert manifest["data"]["path"] == str(delta_csv.resolve())
    assert manifest["contracts"]["delta"]["size"] == pytest.approx(0.001)
    assert manifest["contracts"]["delta"]["lot_min"] == pytest.approx(1.0)
    assert manifest["costs"]["delta"]["taker_fee_rate"] == pytest.approx(0.0001)
    assert manifest["costs"]["delta"]["gst_rate"] == pytest.approx(0.18)
    assert summary["total_commission"] >= 0.0
    assert summary["total_gst"] >= 0.0
    report_text = (adv_dir / "report.md").read_text()
    assert "0.0100%" in report_text
    assert "18.0% GST" in report_text
    assert "0.0236%" in report_text


def test_delta_fees_match_fill_notional_and_18_pct_gst_rule():
    class _Once:
        strategy_id = "once"

        def prepare(self, frame):
            return frame.reset_index(drop=True)

        def at(self, prepared, index):
            return Decision("BUY", 10.0, 100.0, 200.0) if index == 0 else Decision("HOLD")

    frame = pd.DataFrame(
        {
            "ts": pd.date_range("2026-01-01", periods=3, freq="1h", tz="UTC"),
            "open": [48000.0, 48000.0, 50000.0],
            "high": [48100.0, 48100.0, 50100.0],
            "low": [47900.0, 47900.0, 49900.0],
            "close": [48000.0, 48000.0, 50000.0],
        }
    )
    contract = Contract(
        size=0.001,
        point=0.5,
        lot_min=1.0,
        lot_step=1.0,
        lot_max=1000.0,
        leverage=200.0,
        taker_fee_rate=0.0005,
        maker_fee_rate=0.0002,
        gst_rate=0.18,
    )
    delta = regimes()[1].for_contract(contract)
    settings = EngineSettings(
        symbol="BTCUSD",
        timeframe="1hr",
        strategy_id="once",
        regime="delta",
        initial_balance=1000.0,
        sizing_mode="fixed",
        lot=1.0,
        risk_percent=1.0,
        contract=contract,
        min_history=0,
    )
    trade = run_simple(frame, _Once(), settings, delta).trades[0]
    expected_comm = (trade.entry_fill_price + trade.exit_fill_price) * 0.001 * 0.0005
    expected_gst = expected_comm * 0.18
    assert trade.commission == pytest.approx(expected_comm)
    assert trade.gst == pytest.approx(expected_gst)
