"""Hyperparameters and contracts come from the bundle, never from a guess."""

import json
from pathlib import Path

import pytest
import yaml

from backtester.simple.bundle import contract_for, load_parameters


def test_parameters_come_from_the_bundle_default_json():
    params = load_parameters("TrendlineBreakTrendVol", "XAUUSD")

    assert params["rr"] > 0
    assert params["risk_percent"] == 1.0


def test_explicit_overrides_win_over_stored_defaults():
    params = load_parameters("TrendlineBreakTrendVol", "XAUUSD", {"rr": 2.5})

    assert params["rr"] == 2.5


def test_symbol_alias_resolves_to_the_stored_block():
    assert load_parameters("EnsembleBestStrategy", "BTCUSD") == load_parameters(
        "EnsembleBestStrategy", "BTCUSD#"
    )


def test_yaml_override_is_shadowed_by_the_recorded_json_contract():
    """The worker applies YAML first, then the JSON document; match that order."""
    root = Path("strategies/EnsembleBestStrategy")
    yaml_params = yaml.safe_load((root / "strategy.yaml").read_text())["overrides"]["EURUSD"][
        "params"
    ]
    json_params = json.loads((root / "default.json").read_text())["symbols"]["EURUSD"][
        "hyperparameters"
    ]
    shared = set(yaml_params) & set(json_params)
    assert shared  # otherwise this test proves nothing

    params = load_parameters("EnsembleBestStrategy", "EURUSD")
    for key in shared:
        assert params[key] == json_params[key]


def test_missing_symbol_asks_for_explicit_parameters():
    with pytest.raises(ValueError, match="--parameters"):
        load_parameters("ScalpingProV2", "XAUUSD")


def test_explicit_parameters_can_define_a_new_verified_symbol():
    parameters = load_parameters("TrendlineBreakTrendVol", "XAUTUSD", {"rr": 5.0})

    assert parameters["rr"] == 5.0
    assert parameters["risk_percent"] == 1.0


@pytest.mark.parametrize(
    "symbol", ["XAUUSD", "BTCUSD#", "BTCUSD", "ETHUSD", "EURUSD", "GBPUSD", "USDJPY"]
)
def test_contract_specs_resolve_for_every_supported_symbol(symbol):
    contract = contract_for(symbol)

    assert contract.lot_min > 0
    assert contract.lot_step > 0
    assert contract.point > 0
    assert contract.size > 0


def test_unknown_symbol_contract_is_reported_not_guessed():
    with pytest.raises(ValueError, match="contract spec"):
        contract_for("NOSUCHPAIR")


def test_delta_contracts_are_selected_without_changing_mt5_defaults():
    mt5 = contract_for("BTCUSD")
    delta = contract_for("BTCUSD", broker="delta")

    assert mt5.size == 1.0
    assert delta.size == 0.001
    assert delta.point == 0.5
    assert delta.leverage == 200.0


def test_fx_contracts_come_from_simulation_specs_not_the_research_registry():
    """Widening the verified registry would silently change the research jobs."""
    from backtester.contract_specs import SYMBOL_SPECS

    assert "EURUSD" not in SYMBOL_SPECS
    contract = contract_for("EURUSD")

    assert contract.size == 100_000.0
    assert contract.point == 0.00001
    assert contract.leverage == 100.0
