import logging
import time
from datetime import UTC, datetime

from shared.persistence.state import read_state, write_state

logger = logging.getLogger(__name__)

DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]


def publish_watchlist(runtime, *, force: bool = False) -> None:
    now = time.monotonic()
    if not force and now - getattr(runtime, "last_watchlist_sync", 0.0) < 1.0:
        return
    runtime.last_watchlist_sync = now
    config = read_state("watchlist", {})
    symbols = [s for s in (config.get("symbols") or DEFAULT_WATCHLIST) if isinstance(s, str) and s.strip()]
    if not symbols:
        symbols = list(DEFAULT_WATCHLIST)
    try:
        items = runtime.broker.quotes(symbols)
        write_state(
            "watchlist_quotes",
            {
                "items": items,
                "updated_at": datetime.now(UTC).isoformat(),
                "mode": runtime.settings.trading_mode,
                "error": None,
            },
        )
    except Exception as error:
        logger.warning("Watchlist quote refresh failed: %s", error)
        previous = read_state("watchlist_quotes", {})
        write_state(
            "watchlist_quotes",
            {
                "items": previous.get("items", []),
                "updated_at": previous.get("updated_at"),
                "mode": runtime.settings.trading_mode,
                "error": str(error),
            },
        )
