"""Tests for the --weekon weekend entry filter across Simple and Advanced backtesters."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from backend.core.strategies.parameters import validate_parameters
from backtester.advanced.cli import _resolve_runtime_options, build_parser
from backtester.advanced.models import AdvancedConfig
from backtester.advanced.runner import run_advanced
from backtester.simple.costs import regimes
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import WEEKEND_WEEKDAYS, Contract, EngineSettings
from backtester.simple.strategy_cli import _resolve_cli_options


def _weekend_bars() -> pd.DataFrame:
    # Friday 2026-12-11 22:00 UTC through Monday 2026-12-14 02:00 UTC (hourly bars).
    ts = pd.date_range("2026-12-11 22:00", "2026-12-14 02:00", freq="1h", tz="UTC")
    n = len(ts)
    return pd.DataFrame(
        {
            "ts": ts,
            "open": [100.0] * n,
            "high": [101.0] * n,
            "low": [99.0] * n,
            "close": [100.0] * n,
            "volume": [1000.0] * n,
            "spread": [0.0] * n,
        }
    )


class _SelectiveDecider:
    min_history = 0

    def __init__(self, signal_bars: set[int]) -> None:
        self._signal_bars = signal_bars

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return frame

    def at(self, frame: pd.DataFrame, index: int) -> Decision:
        if index in self._signal_bars:
            return Decision("BUY", sl_distance=2.0, tp_distance=4.0, atr=1.0)
        return Decision("HOLD", atr=1.0)


def _settings(*, weekon: bool) -> EngineSettings:
    contract = Contract(size=0.001, point=0.01, lot_min=1.0, lot_step=1.0, lot_max=1000.0, leverage=100.0)
    return EngineSettings(
        symbol="XAUTUSD",
        timeframe="1hr",
        strategy_id="Test",
        regime="delta",
        initial_balance=1000.0,
        sizing_mode="fixed",
        lot=1.0,
        risk_percent=1.0,
        contract=contract,
        min_history=0,
        no_trade_weekdays=WEEKEND_WEEKDAYS if weekon else (),
    )


def test_simple_engine_weekon_blocks_sat_sun_entries_and_resumes_monday():
    frame = _weekend_bars()
    # bar 1 = Fri 23:00 (fills Sat 00:00 -> blocked)
    # bar 12 = Sat 10:00 (fills Sat 11:00 -> blocked)
    # bar 49 = Sun 23:00 (fills Mon 00:00 -> allowed)
    decider = _SelectiveDecider({1, 12, 49})
    delta = next(r for r in regimes() if r.profile == "delta").for_contract(_settings(weekon=True).contract)

    off = run_simple(frame, decider, _settings(weekon=False), delta)
    on = run_simple(frame, decider, _settings(weekon=True), delta)

    assert len(off.trades) == 1  # fills Sat 00:00 when weekon is disabled
    assert datetime.fromisoformat(off.trades[0].entry_time).weekday() == 5

    assert len(on.trades) == 1  # Sat entries blocked, Monday 00:00 entry allowed
    assert datetime.fromisoformat(on.trades[0].entry_time).weekday() == 0
    assert [r["reason"] for r in on.rejections] == ["weekend_no_trade", "weekend_no_trade"]


def test_simple_engine_weekon_holds_friday_open_trade_over_weekend():
    frame = _weekend_bars()
    # bar 0 = Fri 22:00 (fills Fri 23:00 -> allowed); trigger TP on Sat 05:00 (bar 7)
    frame.loc[7, "high"] = 106.0
    decider = _SelectiveDecider({0})
    delta = next(r for r in regimes() if r.profile == "delta").for_contract(_settings(weekon=True).contract)

    res = run_simple(frame, decider, _settings(weekon=True), delta)
    assert len(res.trades) == 1
    assert datetime.fromisoformat(res.trades[0].entry_time).weekday() == 4
    assert datetime.fromisoformat(res.trades[0].exit_time).weekday() == 5
    assert res.trades[0].exit_reason == "TP"


def test_advanced_weekon_blocks_weekend_entries_on_real_strategy_path(tmp_path: Path):
    # Include >= 210 hourly bars across Fri -> Sat/Sun -> Mon/Tue for Luxalgo
    ts = pd.date_range("2026-12-06 00:00", "2026-12-16 00:00", freq="1h", tz="UTC")
    n = len(ts)
    prices = [100.0 + ((i % 10) - 5) * 0.5 for i in range(n)]
    csv_path = tmp_path / "XAUTUSD.csv"
    pd.DataFrame(
        {
            "time_utc": ts.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "open": prices,
            "high": [p + 1.0 for p in prices],
            "low": [p - 1.0 for p in prices],
            "close": [p + 0.2 for p in prices],
            "volume": [500.0] * n,
            "spread": [0.0] * n,
        }
    ).to_csv(csv_path, index=False)

    directory, _ = run_advanced(
        symbol="XAUTUSD",
        timeframe="1hr",
        config=AdvancedConfig(
            strategy="Luxalgo",
            broker="delta",
            initial_balance=100.0,
            monthly_reset_balance=100.0,
            risk_percent=2.0,
            max_loss_per_trade=5.0,
            csv=str(csv_path),
            weekon=True,
        ),
        data_dir=str(tmp_path),
        output=str(tmp_path / "out"),
    )
    trades = pd.read_csv(directory / "trades_XAUTUSD_1hr_delta_advanced.csv")
    if not trades.empty:
        weekdays = pd.to_datetime(trades["entry_time"], utc=True).dt.weekday
        assert not weekdays.isin([5, 6]).any()
    assert "Weekend filter (`--weekon`)" in (directory / "report.md").read_text()


def test_weekon_cli_flags_and_parameter_validation():
    validate_parameters({"weekon": True})
    with pytest.raises(ValueError, match="weekon must be boolean"):
        validate_parameters({"weekon": "yes"})

    adv_parser = build_parser()
    adv_args = adv_parser.parse_args(["--strategy", "Luxalgo", "--symbol", "XAUTUSD", "--weekon"])
    assert _resolve_runtime_options(adv_args, {})[2] is True
    adv_default = adv_parser.parse_args(["--strategy", "Luxalgo", "--symbol", "XAUTUSD"])
    assert _resolve_runtime_options(adv_default, {"weekon": True})[2] is True

    from backtester.simple.cli import parser as simple_parser

    s_args = simple_parser().parse_args(["--strategy", "Luxalgo", "--symbol", "XAUTUSD", "--weekon"])
    assert _resolve_cli_options("Luxalgo", s_args, None)[1] is True


def test_format_points_and_cli_points_output(tmp_path: Path, capsys):
    from backtester.advanced.cli import main as adv_main
    from backtester.simple.strategy_cli import format_points

    assert format_points(850.0) == "+850"
    assert format_points(-220.5) == "-220.5"
    assert format_points(0.0) == "+0"

    ts = pd.date_range("2026-12-06 00:00", "2026-12-16 00:00", freq="1h", tz="UTC")
    n = len(ts)
    prices = [100.0 + ((i % 10) - 5) * 0.5 for i in range(n)]
    csv_path = tmp_path / "XAUTUSD.csv"
    pd.DataFrame(
        {
            "time_utc": ts.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "open": prices,
            "high": [p + 1.0 for p in prices],
            "low": [p - 1.0 for p in prices],
            "close": [p + 0.2 for p in prices],
            "volume": [500.0] * n,
            "spread": [0.0] * n,
        }
    ).to_csv(csv_path, index=False)

    assert (
        adv_main(
            [
                "--strategy",
                "Luxalgo",
                "--symbol",
                "XAUTUSD",
                "--timeframe",
                "1hr",
                "--broker",
                "delta",
                "--csv",
                str(csv_path),
                "--output",
                str(tmp_path / "out"),
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "PNL in points => " in out
