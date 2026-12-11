import numpy as np
import pandas as pd
import pytest

from core.market_data.indicators import calculate_atr, calculate_ema, calculate_rsi
from strategies.EnsembleBestStrategy.python.strategy_v1 import EnsembleStrategy


def candles(count=320):
    close = pd.Series(np.arange(count, dtype=float) + 100)
    return pd.DataFrame({"close": close, "high": close + 1, "low": close - 1, "volume": 10})


@pytest.mark.regression
def test_indicator_known_values_and_warmup():
    frame = candles()
    atr = calculate_atr(frame, 14)
    assert atr.iloc[:13].isna().all()
    assert atr.iloc[13:].eq(2).all()
    assert calculate_rsi(frame, 14).iloc[-1] == 100
    assert calculate_ema(frame, 1).equals(frame.close)


def test_preparation_preserves_input_and_uses_configured_ema():
    original = candles()
    before = original.copy(deep=True)
    result = EnsembleStrategy(config={"ema_fast": 3}).prepare_data(original)
    pd.testing.assert_frame_equal(before, original)
    pd.testing.assert_series_equal(
        result.ema_fast_opt, original.close.ewm(span=3, adjust=False).mean(), check_names=False
    )


def test_preserved_research_loader_has_valid_python_syntax():
    import ast
    from pathlib import Path

    ast.parse(Path("research/backtesting/ma_atr/config/data_loader.py").read_text())
