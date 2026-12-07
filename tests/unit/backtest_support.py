"""Small deterministic fixtures shared by the backtest unit tests."""

import numpy as np
import pandas as pd

from research.backtesting.workflow.config import BacktestConfig, Costs

PARAMS = {
    "ema_fast": 8,
    "ema_slow": 21,
    "rsi_period": 5,
    "rsi_lower": 35,
    "rsi_upper": 65,
    "stoch_lower": 25,
    "stoch_upper": 75,
    "macd_fast": 5,
    "macd_slow": 10,
    "macd_sig": 4,
    "bb_period": 10,
    "bb_std": 2.0,
    "adx_threshold": 5,
    "momentum_period": 5,
    "momentum_threshold": 0.0,
    "volume_period": 10,
    "volume_threshold": 1.0,
    "signal_threshold": 0.1,
    "w_trend": 1.0,
    "w_rsi": 1.0,
    "w_stoch": 1.0,
    "w_macd": 1.0,
    "w_bb": 1.0,
    "w_momentum": 1.0,
    "w_volume": 1.0,
    "use_multitf_filter": False,
    "sl_atr": 1.0,
    "tp_atr": 2.0,
}


def make_frame(n: int = 420, seed: int = 7, *, drift: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(drift, 1.0, n))
    open_ = np.concatenate(([close[0]], close[:-1]))
    high = np.maximum(open_, close) + np.abs(rng.normal(0, 0.5, n))
    low = np.minimum(open_, close) - np.abs(rng.normal(0, 0.5, n))
    volume = rng.integers(500, 1500, n).astype(float)
    return pd.DataFrame(
        {
            "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )


def config(**overrides) -> BacktestConfig:
    values = {
        "symbol": "BTCUSD",
        "timeframe": "1hr",
        "initial_balance": 10000.0,
        "strategy": None,
        "parameters": dict(PARAMS),
        "max_positions": 5,
        "costs": Costs(spread=0.0, slippage_bps=0.0, commission_per_lot=0.0),
    }
    values.update(overrides)
    return BacktestConfig(**values)
