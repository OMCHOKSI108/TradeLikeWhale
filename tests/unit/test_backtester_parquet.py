import pandas as pd

from backtester.data import load_history


def test_load_history_accepts_parquet(tmp_path) -> None:
    folder = tmp_path / "1min_time"
    folder.mkdir()
    frame = pd.DataFrame(
        {
            "ts": pd.date_range("2026-01-01", periods=3, freq="min", tz="UTC"),
            "open": [1.0, 1.1, 1.2],
            "high": [1.1, 1.2, 1.3],
            "low": [0.9, 1.0, 1.1],
            "close": [1.05, 1.15, 1.25],
            "volume": [10, 11, 12],
        }
    )
    frame.to_parquet(folder / "BTCUSD_1min.parquet")

    history = load_history("BTCUSD", "1min", data_dir=tmp_path)

    assert history.path.endswith("BTCUSD_1min.parquet")
    assert history.rows == 3
