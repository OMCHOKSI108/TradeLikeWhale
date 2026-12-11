import pytest

from backend.services.watchlist_service import WatchlistService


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
