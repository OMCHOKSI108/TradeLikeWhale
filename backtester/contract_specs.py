"""Verified broker contract metadata for strategy-specific backtests."""

SYMBOL_SPECS: dict[str, dict] = {
    "XAUUSD": {
        "contract_size": 100.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 100.0,
        "synthetic_spread_pct": 0.0,
        "ask_source": "feed",
    },
    "BTCUSD": {
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 10.0,
        "leverage": 10.0,
        "synthetic_spread_pct": 0.01,
        "ask_source": "synthetic",
    },
    "ETHUSD": {
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 10.0,
        "synthetic_spread_pct": 0.03,
        "ask_source": "synthetic",
    },
}


def spec_for(symbol: str) -> dict:
    """Return the contract spec for ``symbol`` (a trailing ``#`` is ignored)."""
    key = symbol.rstrip("#")
    try:
        return SYMBOL_SPECS[key]
    except KeyError:
        raise ValueError(
            f"{symbol} has no verified contract spec; add it to specs.py first"
        ) from None
