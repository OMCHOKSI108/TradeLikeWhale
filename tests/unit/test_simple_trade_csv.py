"""Trades CSV schema and exact reruns."""

from types import SimpleNamespace

import pandas as pd
import pytest

from backtester.simple.costs import zero_costs
from backtester.simple.decision import Decision
from backtester.simple.engine import run_simple
from backtester.simple.models import Contract, EngineSettings
from backtester.simple.trades import TRADE_COLUMNS, write_trades

CONTRACT = Contract(
    size=1.0, point=0.01, lot_min=0.01, lot_step=0.01, lot_max=100.0, leverage=100.0
)


class Scripted:
    strategy_id = "script"
    params = SimpleNamespace(use_breakeven=False, use_trailing=False)

    def prepare(self, frame):
        return frame.reset_index(drop=True)

    def at(self, prepared, index):
        return Decision("BUY", 1.0, 2.0, 4.0) if index == 0 else Decision("HOLD")


def trades():
    frame = pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=4, freq="1h", tz="UTC"),
            "open": [100.0, 100.0, 100.0, 100.0],
            "high": [101.0, 101.0, 105.0, 101.0],
            "low": [99.0, 99.0, 99.0, 99.0],
            "close": [100.0, 100.0, 102.0, 100.0],
        }
    )
    settings = EngineSettings(
        symbol="XAUUSD",
        timeframe="1hr",
        strategy_id="script",
        regime="mt5",
        initial_balance=10_000.0,
        sizing_mode="fixed",
        lot=1.0,
        risk_percent=1.0,
        contract=CONTRACT,
        min_history=0,
    )
    return run_simple(frame, Scripted(), settings, zero_costs()).trades


def test_csv_columns_and_values(tmp_path):
    path = tmp_path / "trades.csv"
    write_trades(trades(), path)
    frame = pd.read_csv(path)
    assert tuple(frame.columns) == TRADE_COLUMNS
    assert frame.loc[0, "strategy_id"] == "script"
    assert frame.loc[0, "side"] == "BUY"
    assert frame.loc[0, "exit_reason"] == "TARGET"
    assert frame.loc[0, "entry_time"] == "2025-01-01T01:00:00+00:00"
    assert frame.loc[0, "points"] == pytest.approx(
        (frame.loc[0, "exit_price"] - frame.loc[0, "entry_price"]) / CONTRACT.point
    )


def test_repeated_writes_are_byte_identical(tmp_path):
    first, second = tmp_path / "a.csv", tmp_path / "b.csv"
    write_trades(trades(), first)
    write_trades(trades(), second)
    assert first.read_bytes() == second.read_bytes()


def test_empty_run_still_writes_the_header(tmp_path):
    path = tmp_path / "empty.csv"
    write_trades([], path)
    assert path.read_text().strip() == ",".join(TRADE_COLUMNS)


def test_metrics_aliases_exist():
    trade = trades()[0]
    assert trade.pnl == trade.net_pnl
    assert trade.funding_cost == trade.funding
    assert trade.exit_fill_price != trade.entry_fill_price or trade.net_pnl == 0
