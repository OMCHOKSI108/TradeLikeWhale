import logging
import time
from datetime import UTC, datetime

from backend.services.watchlist_service import DEFAULT_DELTA_WATCHLIST
from backend.shared.persistence.state import read_state, write_state

logger = logging.getLogger(__name__)

DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]


def _source(runtime) -> str:
    return "delta" if getattr(runtime.broker, "name", "mt5") == "delta" else "mt5"


def publish_watchlist(runtime, *, force: bool = False) -> None:
    now = time.monotonic()
    if not force and now - getattr(runtime, "last_watchlist_sync", 0.0) < 1.0:
        return
    runtime.last_watchlist_sync = now
    source = _source(runtime)
    if source == "delta" and getattr(runtime, "delta_stream", None) is not None:
        return
    config = read_state(f"watchlist:{source}", None)
    if config is None and source == "mt5":
        config = read_state("watchlist", None)
    has_saved_config = isinstance(config, dict)
    config = config if has_saved_config else {}
    default_symbols = (
        DEFAULT_WATCHLIST
        if source == "mt5" and not has_saved_config
        else DEFAULT_DELTA_WATCHLIST
        if source == "delta" and not has_saved_config
        else []
    )
    symbols = [
        s for s in (config.get("symbols") or default_symbols) if isinstance(s, str) and s.strip()
    ]
    if not symbols and not has_saved_config:
        symbols = list(read_state(f"symbols:{source}", []) or [])
    try:
        items = runtime.broker.quotes(symbols)
        payload = {
            "items": items,
            "updated_at": datetime.now(UTC).isoformat(),
            "mode": runtime.settings.trading_mode,
            "error": None,
        }
        write_state(f"watchlist_quotes:{source}", payload)
        if source == "mt5":
            write_state(
                "watchlist_quotes",
                payload,
            )
    except Exception as error:
        logger.warning("Watchlist quote refresh failed: %s", error)
        previous = read_state(f"watchlist_quotes:{source}", {})
        payload = {
            "items": previous.get("items", []),
            "updated_at": previous.get("updated_at"),
            "mode": runtime.settings.trading_mode,
            "error": str(error),
        }
        write_state(f"watchlist_quotes:{source}", payload)
        if source == "mt5":
            write_state("watchlist_quotes", payload)
