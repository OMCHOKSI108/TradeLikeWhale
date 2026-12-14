"""Presets must stay explicit, valid and faithful to the EA default."""

import pathlib
import re

import pytest

from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.presets import PRESETS, build

EA_SOURCE = pathlib.Path("research/catalog/LuxAlgoV1/mql5/strategy_v1.mq5")


def _ea_inputs() -> dict[str, str]:
    """Parsed ``InpX = value;`` pairs from the MQL5 source."""
    text = EA_SOURCE.read_text()
    return {
        name: value.strip()
        for name, value in re.findall(r"^input\s+\S+\s+(\w+)\s*=\s*([^;]+);", text, flags=re.M)
    }


def test_ea_default_is_the_literal_params_object() -> None:
    assert build("ea_default") == TrendlineParams()


def test_every_preset_returns_validated_params() -> None:
    for name in PRESETS:
        params = build(name)
        assert isinstance(params, TrendlineParams)
        assert params.rr > 0
        assert params.trend_filter in {"off", "adx", "ema", "adx_ema", "htf_ema"}


def test_presets_only_change_documented_knobs() -> None:
    base = TrendlineParams()
    for name, overrides in PRESETS.items():
        params = build(name)
        diff = {
            field
            for field in TrendlineParams.__dataclass_fields__
            if getattr(params, field) != getattr(base, field)
        }
        assert diff == set(overrides), f"{name} changed unexpected fields: {diff - set(overrides)}"


def test_overrides_win_over_the_preset() -> None:
    params = build("trend_vol", rr=2.0, initial_balance=25_000.0)
    assert params.rr == 2.0
    assert params.initial_balance == 25_000.0
    assert params.min_atr_pct == 0.12


def test_unknown_preset_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown preset"):
        build("does_not_exist")


@pytest.mark.skipif(not EA_SOURCE.exists(), reason="MQL5 sources not present")
def test_trend_vol_preset_matches_the_shipped_ea() -> None:
    """The .mq5 defaults and the preset must not drift apart."""
    if "InpRR" not in EA_SOURCE.read_text():
        pytest.skip("archived LuxAlgo source has no trend_vol parity contract")
    ea = _ea_inputs()
    params = build("trend_vol")
    expected = {
        "length": (ea["InpLength"], int),
        "rr": (ea["InpRR"], float),
        "sl_atr_period": (ea["InpSLAtrPeriod"], int),
        "sl_atr_mult": (ea["InpSLAtrMult"], float),
        "min_atr_pct": (ea["InpMinAtrPct"], float),
        "htf_ema_period": (ea["InpHtfEmaPeriod"], int),
        "ema_slope_bars": (ea["InpEmaSlopeBars"], int),
        "breakeven_r": (ea["InpBreakEvenR"], float),
        "trail_start_r": (ea["InpTrailStartR"], float),
        "trail_atr_mult": (ea["InpTrailAtrMult"], float),
    }
    for field, (raw, cast) in expected.items():
        assert getattr(params, field) == cast(raw), f"{field} drifted from the EA"

    enum_map = {
        "TF_HTF_EMA": "htf_ema",
        "TF_ADX_EMA": "adx_ema",
        "TF_OFF": "off",
        "SL_ATR": "atr",
        "SL_SWING": "swing",
    }
    assert params.trend_filter == enum_map[ea["InpTrendFilter"]]
    assert params.sl_mode == enum_map[ea["InpSLMode"]]
    assert params.use_breakeven is (ea["InpUseBreakEven"] == "true")
    assert params.use_trailing is (ea["InpUseTrailing"] == "true")
    assert params.no_trade_weekdays == ((5, 6) if ea["InpNoWeekendTrades"] == "true" else ())

    htf_minutes = {"PERIOD_H1": 60, "PERIOD_H2": 120, "PERIOD_H4": 240, "PERIOD_D1": 1440}
    assert params.htf_minutes == htf_minutes[ea["InpHtf"]]
