"""Expected signals from the existing implementation, not a replacement algorithm."""

import pytest

from strategies.EnsembleBestStrategy.python.strategy_v1 import EnsembleStrategy

BASE = {
    "close": 100,
    "adx": 25,
    "ema_fast_opt": 100,
    "ema_slow_opt": 100,
    "rsi_opt": 50,
    "stoch_k": 50,
    "macd_opt": 0,
    "macd_signal_opt": 0,
    "bb_lower_opt": 90,
    "bb_upper_opt": 110,
    "momentum": 0,
    "volume_ratio": 1,
}


@pytest.mark.regression
@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, ("HOLD", 0)),
        ({"rsi_opt": 20}, ("BUY", 1)),
        ({"rsi_opt": 80}, ("SELL", -1)),
        ({"adx": 24, "rsi_opt": 20}, ("HOLD", 0)),
        ({"ema_fast_opt": 99, "ema_slow_opt": 98}, ("BUY", 1)),
        ({"ema_fast_opt": 101, "ema_slow_opt": 102}, ("SELL", -1)),
        ({"rsi_opt": 20, "stoch_k": 80}, ("BUY", 1)),
        ({"rsi_opt": 20, "stoch_k": 90}, ("HOLD", 0)),
    ],
)
def test_legacy_signals(changes, expected):
    assert EnsembleStrategy().generate_signal(BASE | changes) == expected


def test_threshold_is_strict_and_ai_inputs_remain_optional():
    strategy = EnsembleStrategy(config={"signal_threshold": 1, "w_lstm": 1, "w_rl": 1})
    assert strategy.generate_signal(BASE | {"rsi_opt": 20}) == ("HOLD", 1)
    assert strategy.generate_signal(BASE, lstm_pred=0.7, rl_action=1) == ("BUY", 2)
