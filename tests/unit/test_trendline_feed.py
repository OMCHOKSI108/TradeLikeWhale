"""Higher traded timeframes must aggregate the M15 bid/ask feed exactly."""

import pandas as pd
import pytest

from backtester.bid_ask_feed import RESAMPLE_RULES, resample_bid_ask


def test_bid_ask_feed_has_a_backtester_owner() -> None:
    from pathlib import Path

    assert resample_bid_ask.__module__ == "backtester.bid_ask_feed"
    assert not Path("research/backtesting/feed.py").exists()


def _frame(minutes: int = 60) -> pd.DataFrame:
    ts = pd.date_range("2024-01-02 00:00", periods=minutes // 5, freq="5min", tz="UTC")
    base = pd.Series(range(len(ts)), dtype=float)
    return pd.DataFrame(
        {
            "ts": ts,
            "open": 100 + base,
            "high": 101 + base,
            "low": 99 + base,
            "close": 100.5 + base,
            "ask_open": 100.1 + base,
            "ask_high": 101.1 + base,
            "ask_low": 99.1 + base,
            "ask_close": 100.6 + base,
            "volume": 1 + base,
        }
    )


def test_resample_aggregates_bid_and_ask_ohlc() -> None:
    out = resample_bid_ask(_frame(), "30min")
    assert list(out["ts"]) == list(
        pd.date_range("2024-01-02 00:00", periods=2, freq="30min", tz="UTC")
    )
    first = out.iloc[0]
    block = _frame().iloc[:6]
    assert first["open"] == block["open"].iloc[0]
    assert first["high"] == block["high"].max()
    assert first["low"] == block["low"].min()
    assert first["close"] == block["close"].iloc[-1]
    assert first["ask_open"] == block["ask_open"].iloc[0]
    assert first["ask_high"] == block["ask_high"].max()
    assert first["ask_low"] == block["ask_low"].min()
    assert first["ask_close"] == block["ask_close"].iloc[-1]
    assert first["volume"] == block["volume"].sum()


def test_resample_keeps_a_positive_spread() -> None:
    out = resample_bid_ask(_frame(), "60min")
    assert (out["ask_open"] > out["open"]).all()
    assert (out["ask_close"] > out["close"]).all()


@pytest.mark.parametrize("alias,native", [("1h", "1hr"), ("4h", "4hr")])
def test_hour_aliases_share_a_rule(alias: str, native: str) -> None:
    assert RESAMPLE_RULES[alias] == RESAMPLE_RULES[native]


def test_all_rules_are_clock_multiples_of_m15() -> None:
    for timeframe, rule in RESAMPLE_RULES.items():
        minutes = int(rule.removesuffix("min"))
        assert minutes % 15 == 0, timeframe


@pytest.mark.parametrize("rule", sorted(set(RESAMPLE_RULES.values())))
def test_every_mapped_rule_is_a_valid_pandas_frequency(rule: str) -> None:
    out = resample_bid_ask(_frame(), rule)
    assert not out.empty
    assert out["ts"].is_monotonic_increasing
