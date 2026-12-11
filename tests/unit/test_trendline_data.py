"""Data-loader tests for the trendline backtest."""

import pandas as pd
import pytest

from strategies.TrendlineBreakTrendVol.python.data import load_frame


def write_csv(root, name, columns):
    folder = root / "15min_time"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}_15min.csv"
    pd.DataFrame(columns).to_csv(path, index=False)
    return path


def builder(rows):
    return {
        "ts": [r[0] for r in rows],
        "open": [r[1] for r in rows],
        "high": [r[2] for r in rows],
        "low": [r[3] for r in rows],
        "close": [r[4] for r in rows],
        "ask_open": [r[5] for r in rows],
        "ask_high": [r[6] for r in rows],
        "ask_low": [r[7] for r in rows],
        "ask_close": [r[8] for r in rows],
    }


def test_loader_sorts_dedupes_and_filters(tmp_path):
    rows = [
        ("2024-01-01 00:15:00", 2, 3, 1, 2.5, 2.4, 3.4, 1.4, 2.9),
        ("2024-01-01 00:00:00", 1, 2, 0.5, 1.5, 1.4, 2.4, 0.9, 1.9),
        ("2024-01-01 00:15:00", 2, 3, 1, 2.6, 2.4, 3.4, 1.4, 3.0),
        ("2024-01-02 00:00:00", 3, 4, 2, 3.5, 3.4, 4.4, 2.4, 3.9),
    ]
    write_csv(tmp_path, "XAUUSD#", builder(rows))
    frame, path = load_frame(
        "XAUUSD", "15min", start="2024-01-01", end="2024-01-02", data_dir=str(tmp_path)
    )
    assert path.name == "XAUUSD#_15min.csv"
    assert len(frame) == 2
    assert frame["ts"].is_monotonic_increasing
    assert frame["close"].iloc[1] == 2.6


def test_loader_rejects_missing_ask_columns(tmp_path):
    folder = tmp_path / "15min_time"
    folder.mkdir()
    pd.DataFrame(
        {
            "ts": ["2024-01-01 00:00:00"],
            "open": [1],
            "high": [2],
            "low": [0.5],
            "close": [1.5],
        }
    ).to_csv(folder / "XAUUSD#_15min.csv", index=False)
    with pytest.raises(ValueError, match="missing bid/ask"):
        load_frame("XAUUSD", data_dir=str(tmp_path))


def test_loader_lists_available_files_when_symbol_missing(tmp_path):
    (tmp_path / "15min_time").mkdir()
    with pytest.raises(FileNotFoundError, match="Available"):
        load_frame("XAUUSD", data_dir=str(tmp_path))
