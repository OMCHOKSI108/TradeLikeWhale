"""Presets must stay explicit, valid and faithful to the EA default."""

import pytest

from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.presets import PRESETS, build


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
