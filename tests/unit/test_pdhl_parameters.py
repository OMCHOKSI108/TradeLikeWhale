"""Parameter and trend-filter contracts for the PDHL strategy."""

from dataclasses import replace

import pandas as pd
import pytest

from research.backtesting.pdhl.params import PdhParams, build
from research.backtesting.pdhl.signals import prepare


def frame(rows: list[tuple[str, float, float, float, float]]) -> pd.DataFrame:
    data = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"])
    data["ts"] = pd.to_datetime(data["ts"], utc=True)
    for column in ("ask_open", "ask_high", "ask_low", "ask_close"):
        data[column] = data[column.replace("ask_", "")] + 0.10
    return data


def params(**overrides) -> PdhParams:
    return build(ema_period=3, ema_slope_bars=1, sl_atr_period=2, **overrides)


def test_unknown_overrides_are_rejected() -> None:
    with pytest.raises(ValueError, match="unknown PDHL parameter"):
        build(rr=3.0, ema_lenght=20)


def test_spec_defaults_match_the_requested_rules() -> None:
    spec = PdhParams()
    assert spec.rr == 3.0
    assert spec.trail_lock == 0.5
    assert spec.rr > 1


def test_ema_trend_filter_is_respected() -> None:
    rows = [
        ("2026-01-01 08:00", 100, 104, 96, 100),
        ("2026-01-01 08:15", 100, 110, 90, 100),
        ("2026-01-01 08:30", 100, 106, 94, 101),
        ("2026-01-02 08:00", 101, 106, 101, 105),
        ("2026-01-02 08:15", 105, 111, 104, 105),
        ("2026-01-02 08:30", 105, 109, 104, 108),
    ]
    data = prepare(frame(rows), params())
    assert (data["signal_side"] != 0).sum() == 0


def test_lookback_is_pinned_to_one_session() -> None:
    with pytest.raises(ValueError, match="immediately previous session"):
        replace(PdhParams(), pdh_lookback_days=2)
