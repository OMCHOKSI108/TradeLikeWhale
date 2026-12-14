from backtester.specs import canonical_symbol, data_candidates, spec_for
from backtester.specs import canonical_symbol as legacy_canonical_symbol


def test_backtester_specs_are_canonical_and_legacy_compatible() -> None:
    assert canonical_symbol is legacy_canonical_symbol
    assert spec_for("BTCUSD") == spec_for("BTCUSD#")


def test_canonical_backtester_supports_existing_fx_datasets_with_explicit_contracts():
    for symbol in ("EURUSD", "GBPUSD", "USDJPY"):
        assert canonical_symbol(symbol) == symbol
        assert data_candidates(symbol) == (symbol,)
        assert spec_for(symbol).contract_size == 100_000
        assert spec_for(symbol).lot_min == 0.01
        assert spec_for(symbol).lot_step == 0.01


def test_delta_only_symbols_are_accepted_without_mt5_aliasing():
    assert canonical_symbol("XAUTUSD") == "XAUTUSD"
    assert canonical_symbol("PAXGUSD") == "PAXGUSD"
