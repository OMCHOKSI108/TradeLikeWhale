"""Portfolio determinism and chronological drawdown contracts."""

import numpy as np
import pandas as pd
import pytest

from strategies.TrendlineBreakTrendVol.python.portfolio import run_portfolio
from strategies.TrendlineBreakTrendVol.python.presets import build_monthly


def _frame(prices: list[float], start="2025-01-06 00:00") -> pd.DataFrame:
    ts = pd.date_range(start, periods=len(prices), freq="15min", tz="UTC")
    close = np.asarray(prices, dtype=float)
    return pd.DataFrame(
        {
            "ts": ts,
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": 1000.0,
            "ask_open": close + 0.05,
            "ask_high": close + 0.55,
            "ask_low": close - 0.45,
            "ask_close": close + 0.05,
        }
    )


def test_portfolio_is_deterministic_and_shares_one_balance(monkeypatch):
    from strategies.TrendlineBreakTrendVol.python import portfolio

    def fake_prepare(frame, params):
        out = frame.copy()
        out["atr_sl"] = 1.0
        out["atr_trail"] = 1.0
        out["last_ph"] = frame["high"].max()
        out["last_pl"] = frame["low"].min()
        out["signal_buy"] = False
        out["signal_sell"] = False
        out.loc[3, "signal_buy"] = True
        out.loc[6, "signal_sell"] = True
        out["warmup"] = False
        return out

    monkeypatch.setattr(portfolio, "prepare", fake_prepare)
    frames = {"XAUUSD": _frame([2000 + i for i in range(20)])}
    params = {
        "XAUUSD": build_monthly(
            "XAUUSD", rr=1.5, htf_minutes=240, min_range_atr=0.0, volume_mult=0.0
        )
    }
    first = run_portfolio(frames, params, mode="compound")
    second = run_portfolio(frames, params, mode="compound")
    assert [(t.entry_time, t.exit_time, t.net_pnl) for t in first.trades] == [
        (t.entry_time, t.exit_time, t.net_pnl) for t in second.trades
    ]
    assert first.trades
    assert all(t.symbol == "XAUUSD" for t in first.trades)
    assert first.equity_curve[-1]["balance"] == pytest.approx(
        params["XAUUSD"].initial_balance + sum(t.net_pnl for t in first.trades)
    )


def test_intramonth_drawdown_is_chronological_not_min_over_max(monkeypatch):
    from strategies.TrendlineBreakTrendVol.python import portfolio

    def fake_prepare(frame, params):
        out = frame.copy()
        out["atr_sl"] = 1.0
        out["atr_trail"] = 1.0
        out["last_ph"] = frame["high"].max()
        out["last_pl"] = frame["low"].min()
        out["signal_buy"] = False
        out["signal_sell"] = False
        out.loc[3, "signal_buy"] = True
        out["warmup"] = False
        return out

    monkeypatch.setattr(portfolio, "prepare", fake_prepare)
    frames = {"XAUUSD": _frame([2000 + 3 * i for i in range(40)])}
    params = {
        "XAUUSD": build_monthly(
            "XAUUSD",
            rr=5.0,
            htf_minutes=240,
            min_range_atr=0.0,
            volume_mult=0.0,
            chop_filter=False,
            initial_balance=10_000.0,
        )
    }
    result = run_portfolio(frames, params, mode="compound")
    for row in result.monthly:
        assert row["max_intramonth_dd_pct"] <= 0.0
        if row["net_pnl"] >= 0 and row["trades"]:
            assert row["max_intramonth_dd_pct"] > -2.0
