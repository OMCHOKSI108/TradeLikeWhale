from pathlib import Path

from backtester.contract_specs import SYMBOL_SPECS, spec_for


def test_verified_contract_registry_has_a_backtester_owner() -> None:
    assert spec_for("BTCUSD#") is SYMBOL_SPECS["BTCUSD"]
    assert spec_for.__module__ == "backtester.contract_specs"
    assert not Path("research/backtesting/contract_specs.py").exists()
