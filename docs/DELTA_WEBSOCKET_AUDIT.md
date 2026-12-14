# Delta Market-Data Streaming Audit

## Current delivery path

Delta prices currently reach the UI through the following path:

1. `backend/worker/monitoring/watchlist.py` calls `runtime.broker.quotes(symbols)`.
2. `backend/brokers/delta/market_data.py` performs REST requests to
   `GET /v2/tickers/{symbol}` and, when needed, `GET /v2/products/{symbol}`.
3. The worker writes the complete quote list to `watchlist_quotes:delta` in
   persistent state approximately once per second.
4. `backend/services/watchlist_service.py` merges that state into the watchlist
   response.
5. `frontend/src/hooks/useWatchlist.ts` polls `/api/watchlist` every second.
   Overview and Watchlist consume this same response, so they are consistent but
   not push-driven.

## Findings

- No Delta public WebSocket client or backend publisher currently exists.
- The existing WebSocket implementation is the MT5 gateway stream and is not
  suitable for Delta.
- The worker performs full watchlist REST refreshes instead of maintaining a
  process-local market-data cache.
- The frontend creates no Delta socket, but it does continuously poll the API.
- Current Delta quote parsing uses floating-point values and combines ticker and
  order-book data into one REST snapshot; it does not preserve channel-specific
  timestamps.
- Watchlist state is persisted, while live quote state is also persisted on each
  refresh. This should be reduced to periodic/recovery persistence once the
  streaming cache is in place.
- Strategy evaluation currently uses the broker quote surface independently;
  this task must not couple it to frontend delivery or alter execution logic.

## Target change boundary

The first implementation slice will add a Delta-specific parser/cache and
connection manager with deterministic backend.tests. Subsequent slices will connect it
to the worker lifecycle, expose a backend WebSocket to the frontend, remove live
quote polling, and add live integration/latency measurements.

Reference: [Delta Exchange WebSocket documentation](https://docs.delta.exchange/).
