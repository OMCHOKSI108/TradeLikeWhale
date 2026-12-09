"""Per-symbol contract specs used by the trendline backtests.

Kept in its own dependency-free module so the API can import it without
pulling pandas/recharts-level research dependencies, and so the portfolio
backtest and the stored-run job share one source of truth.

Only symbols that appear here can be backtested. Adding a symbol means
verifying its contract size, point size and lot limits against the broker
first - do not guess them, a wrong contract size silently changes every PnL.
"""

SYMBOL_SPECS: dict[str, dict] = {
    "XAUUSD": {
        # 100 oz/lot, point 0.01 - matches the stored trendline reports
        "contract_size": 100.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 100.0,
        # The MT5 file already carries real ask columns.
        "synthetic_spread_pct": 0.0,
        "ask_source": "feed",
    },
    "BTCUSD": {
        # 1 BTC/lot - standard CFD sizing on most brokers
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 10.0,
        "leverage": 10.0,
        # Bid-only feed: 0.01% of close (~$10 on $100k BTC)
        "synthetic_spread_pct": 0.01,
        "ask_source": "synthetic",
    },
    "ETHUSD": {
        # 1 ETH/lot
        "contract_size": 1.0,
        "point": 0.01,
        "lot_min": 0.01,
        "lot_step": 0.01,
        "lot_max": 100.0,
        "leverage": 10.0,
        # Bid-only feed: 0.03% of close (~$0.9 on $3k ETH)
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
