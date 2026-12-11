"""Weekend-zone execution contracts for the trendline simulator."""

import numpy as np
import pandas as pd

from strategies.TrendlineBreakTrendVol.python import simulate
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams


def _weekend_frame(n: int = 8) -> pd.DataFrame:
    base = np.full(n, 2000.0)
    return pd.DataFrame(
        {
            "ts": pd.date_range("2024-01-05 23:15", periods=n, freq="15min", tz="UTC"),
            "open": base,
            "high": base + 1,
            "low": base - 1,
            "close": base,
            "ask_open": base + 0.4,
            "ask_high": base + 1.4,
            "ask_low": base - 0.6,
            "ask_close": base + 0.4,
        }
    )


def _weekend_prepare(frame: pd.DataFrame, params: TrendlineParams) -> pd.DataFrame:
    out = frame.copy()
    out["atr_sl"] = 1.0
    out["atr_trail"] = 1.0
    out["last_ph"] = 2100.0
    out["last_pl"] = 1900.0
    out["signal_buy"] = False
    out["signal_sell"] = False
    out["warmup"] = False
    return out


def test_weekend_zone_blocks_the_pending_entry(monkeypatch):
    def with_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[2, "signal_buy"] = True
        return out

    monkeypatch.setattr(simulate, "prepare", with_signal)
    frame = _weekend_frame()
    result = simulate.run(frame, TrendlineParams(no_trade_weekdays=(5, 6)))
    assert result.trades == []
    assert result.skipped[0]["reason"] == "no-trade day"
    assert simulate.run(frame, TrendlineParams()).trades


def test_weekend_zone_holds_an_open_position(monkeypatch):
    def early_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[0, "signal_buy"] = True
        return out

    monkeypatch.setattr(simulate, "prepare", early_signal)
    result = simulate.run(_weekend_frame(n=6), TrendlineParams(no_trade_weekdays=(5, 6)))
    assert result.trades
    assert result.trades[-1].exit_reason == "END"
    assert result.trades[-1].exit_time == "2024-01-06 00:30:00"


def test_weekend_zone_still_allows_the_stop_or_target(monkeypatch):
    def early_signal(frame, params):
        out = _weekend_prepare(frame, params)
        out.loc[0, "signal_buy"] = True
        return out

    monkeypatch.setattr(simulate, "prepare", early_signal)
    frame = _weekend_frame(n=6)
    frame.loc[3, ["high", "ask_high"]] = 2010.0
    result = simulate.run(frame, TrendlineParams(no_trade_weekdays=(5, 6)))
    assert result.trades[-1].exit_reason == "TP"
    assert result.trades[-1].exit_time == "2024-01-06 00:00:00"
