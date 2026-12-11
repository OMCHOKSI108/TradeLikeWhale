from pathlib import Path

import pandas as pd
import pytest

from research.backtesting.workflow.data import DataUnavailable, load_history
from tests.artifacts import requires_artifacts

HEADER = "ts,open,high,low,close,volume\n"


def write(tmp_path: Path, symbol: str, rows: str) -> Path:
    folder = tmp_path / "1hr_time"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{symbol}_1hr.csv"
    path.write_text(HEADER + rows)
    return path


def test_symbol_alias_orders_rows_and_uses_utc(tmp_path):
    write(
        tmp_path,
        "BTCUSD#",
        "2025-01-01 02:00,101,102,100,101.5,10\n"
        "2025-01-01 01:00,100,101,99,100.5,10\n"
        "2025-01-01 01:00,100,101,99,100.5,10\n",
    )
    history = load_history("BTCUSD", "1hr", data_dir=tmp_path)
    assert history.resolved_symbol == "BTCUSD#"
    assert history.rows == 2
    assert list(history.frame["close"]) == [100.5, 101.5]
    assert str(history.frame["ts"].dt.tz) == "UTC"


def test_empty_and_missing_files_raise_clear_errors(tmp_path):
    write(tmp_path, "BTCUSD#", "")
    with pytest.raises(DataUnavailable, match="Empty historical file"):
        load_history("BTCUSD", "1hr", data_dir=tmp_path)
    with pytest.raises(DataUnavailable, match="No historical data"):
        load_history("ETHUSD", "1hr", data_dir=tmp_path)


def test_partial_rows_are_dropped_and_counted(tmp_path):
    write(
        tmp_path,
        "ETHUSD#",
        "2025-01-01 01:00,100,101,99,100.5,10\n"
        "2025-01-01 02:00,100,98,99,100.5,10\n"
        "2025-01-01 03:00,100,101,99,,10\n"
        "2025-01-01 04:00,100,101,99,100.5,10\n",
    )
    history = load_history("ETHUSD", "1hr", data_dir=tmp_path)
    assert history.rows == 2
    assert history.dropped_rows == 2


def test_date_filter_and_minimum_are_enforced(tmp_path):
    write(
        tmp_path,
        "XAUUSD#",
        "2025-01-01 01:00,100,101,99,100.5,10\n"
        "2025-01-01 02:00,101,102,100,101.5,10\n"
        "2025-01-01 03:00,102,103,101,102.5,10\n",
    )
    history = load_history(
        "XAUUSD", "1hr", data_dir=tmp_path, start="2025-01-01 02:00", end="2025-01-01 03:00"
    )
    assert history.rows == 2
    assert history.start == pd.Timestamp("2025-01-01 02:00", tz="UTC")
    with pytest.raises(DataUnavailable, match="need 4"):
        load_history("XAUUSD", "1hr", data_dir=tmp_path, minimum=4)


def test_retired_and_unknown_symbols_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="Retired symbol"):
        load_history("BTCUSDm", "1hr", data_dir=tmp_path)
    with pytest.raises(ValueError, match="Unsupported backtest symbol"):
        load_history("AUDUSD", "1hr", data_dir=tmp_path)


@requires_artifacts("data/15min_time/XAUUSD_15min.csv")
def test_missing_xau_30min_history_is_derived_from_complete_15min_pairs():
    history = load_history("XAUUSD", "30min", data_dir="data")

    assert "data/15min_time/XAUUSD" in history.path
    assert history.path.endswith("_15min.csv")
    assert history.meta()["derived_from"] == "15min"
    assert history.rows > 1000
    gaps = history.frame["ts"].diff().dropna().dt.total_seconds()
    assert (gaps > 0).all()
    assert (gaps % (30 * 60) == 0).all()
