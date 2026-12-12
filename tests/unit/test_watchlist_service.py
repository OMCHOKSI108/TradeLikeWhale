import pytest

from backend.services.watchlist_service import DEFAULT_DELTA_WATCHLIST, WatchlistService


def test_watchlist_service_validates_and_deduplicates_symbols() -> None:
    service = WatchlistService(read_state=lambda *_: {}, write_state=lambda *_: None)

    assert service.validate_symbol(" BTCUSD# ") == "BTCUSD#"
    assert service.normalize_symbols(["EURUSD", "EURUSD", " BTCUSD# "]) == ["EURUSD", "BTCUSD#"]


def test_watchlist_service_rejects_invalid_symbols() -> None:
    service = WatchlistService(read_state=lambda *_: {}, write_state=lambda *_: None)

    with pytest.raises(ValueError, match="Invalid symbol name"):
        service.validate_symbol("../secrets")


def test_watchlist_service_builds_stale_quote_response() -> None:
    service = WatchlistService(
        read_state=lambda key, default=None: (
            {"symbols": ["EURUSD"]}
            if key == "watchlist"
            else {"items": [], "updated_at": None}
            if key == "watchlist_quotes"
            else default
        ),
        write_state=lambda *_: None,
    )

    result = service.response()

    assert result["symbols"] == ["EURUSD"]
    assert result["stale"] is True
    assert result["items"] == [{"symbol": "EURUSD", "available": False}]


def test_watchlist_service_keeps_independent_watchlists_per_source() -> None:
    state = {
        "market_data_source": "delta",
        "watchlist:delta": {"symbols": ["BTCUSD"]},
        "watchlist:mt5": {"symbols": ["EURUSD"]},
        "watchlist_quotes:delta": {"items": [], "updated_at": None},
        "symbols:delta": ["BTCUSD", "ETHUSD"],
    }
    writes = []
    service = WatchlistService(
        read_state=lambda key, default=None: state.get(key, default),
        write_state=lambda key, value: writes.append((key, value)),
    )

    assert service.active_source() == "delta"
    assert service.response()["source"] == "delta"
    assert service.pinned_symbols() == ["BTCUSD"]
    service.add("ETHUSD")
    assert writes[-1] == ("watchlist:delta", {"symbols": ["BTCUSD", "ETHUSD"]})

    with pytest.raises(ValueError, match="not available for delta"):
        service.add("EURUSD")


def test_delta_watchlist_has_safe_default_symbols_when_not_configured() -> None:
    service = WatchlistService(read_state=lambda _key, default=None: default)

    assert len(service.pinned_symbols("delta")) >= 10
    assert {"BTCUSD", "ETHUSD", "XAUTUSD", "PAXGUSD"}.issubset(service.pinned_symbols("delta"))


def test_delta_default_symbols_are_valid_for_watchlist_add_remove() -> None:
    state = {"symbols:delta": []}
    service = WatchlistService(
        read_state=lambda key, default=None: state.get(key, default),
        write_state=lambda key, value: state.__setitem__(key, value),
    )

    service.add("BTCUSD", "delta")

    assert service.pinned_symbols("delta") == DEFAULT_DELTA_WATCHLIST


def test_watchlist_response_prefers_live_delta_cache_over_persisted_quotes() -> None:
    service = WatchlistService(
        read_state=lambda key, default=None: (
            {"symbols": ["BTCUSD"]}
            if key == "watchlist:delta"
            else {"items": [], "updated_at": None}
            if key == "watchlist_quotes:delta"
            else default
        ),
        live_snapshot=lambda _symbols: [
            {
                "symbol": "BTCUSD",
                "status": "LIVE",
                "last_price": "100.125",
                "bid": "100.0",
                "ask": "100.25",
                "spread": "0.25",
                "day_change": "1.25",
                "day_change_percent": "1.26",
                "updated_at": "2026-12-12T00:00:00+00:00",
            }
        ],
    )

    result = service.response("delta")

    assert result["items"][0]["price"] == 100.125
    assert result["items"][0]["bid"] == 100.0
    assert result["items"][0]["market_open"] is True
