# MT5 Market Data Streaming Audit

Status: Discovery complete; implementation not started.

Scope: Task 3 in `TASKS/tasks.md`. This audit is based on the current checkout and
preserves the existing HTTP quote path, worker execution path, broker adapters, and
frontend contracts.

## Existing market-data flow

### MT5 path

```text
MT5 terminal / bridge
  -> backend.brokers.mt5.gateway.session.terminal()
  -> gateway reads._quote_item() / reads.quotes()
  -> GET mt5-gateway /v1/quotes
  -> backend.brokers.mt5.client.broker.GatewayBroker.quotes()
  -> backend.worker.monitoring.watchlist.publish_watchlist()
  -> shared state: watchlist_quotes:mt5
  -> backend.api.routes.watchlist + WatchlistService.response()
  -> GET /api/watchlist?source=mt5
  -> Next.js useWatchlist() and dashboard/watchlist components
```

The gateway is the only runtime owner of the native MT5 package. It resolves broker
symbol aliases, calls `symbol_info_tick`, calculates a current-day change from D1
rates, and returns bid, ask, price, spread, market-open status, and the broker tick
timestamp. It currently exposes HTTP reads and order mutations; it has no socket
receiver or WebSocket route.

The worker refreshes the watchlist at most once per second in its 500 ms runtime loop.
Each refresh performs a broker quote request and writes the complete watchlist payload
to the database-backed state repository. The API then reshapes that state and marks
it stale after 15 seconds.

The frontend's `useWatchlist` query polls `/api/watchlist` once per second, including
when the browser is backgrounded. Dashboard summary cards, the watchlist table,
connection status, and the manual order ticket consume this shared query hook. There
is no browser WebSocket client or centralized streaming store today.

## Current latency and load bottlenecks

1. MT5 quote retrieval is request/response HTTP rather than event-driven. A tick can
   wait for the next worker refresh and gateway request.
2. The gateway calls `symbol_info_tick` and D1 rates per requested symbol. The D1
   lookup is unnecessary for every tick and increases terminal/bridge work.
3. The worker writes a full watchlist payload to shared state on every refresh. This
   is not a per-tick write, but it still couples live delivery to persistence latency.
4. The API performs a state read and response shaping for every browser poll.
5. Every frontend consumer receives updates through React Query invalidation/polling;
   there is no subscription filtering or render coalescing.
6. `server_time` currently comes from the MT5 tick's second-resolution `time` field.
   The existing payload does not preserve `time_msc`, sequence numbers, receive
   timestamps, or per-symbol stream health.

No measured end-to-end latency is claimed: the current protocol does not carry enough
timestamps to distinguish broker, gateway, persistence, API, and browser delay.

## Reusable components

- `backend/brokers/mt5/gateway/session.py`: isolated MT5 ownership and connection
  lock; retain as the native-terminal boundary.
- `backend/brokers/mt5/gateway/reads.py`: symbol alias resolution and quote schema
  source; extract normalization carefully rather than duplicating it.
- `backend/brokers/mt5/client/broker.py`: existing Linux-side gateway client and
  order safety behavior; do not route execution through the stream.
- `backend/worker/monitoring/watchlist.py`: current watchlist configuration and broker
  selection; retain as a fallback/health path while streaming is introduced.
- `backend/services/watchlist_service.py` and `backend/api/routes/watchlist.py`:
  existing symbol/source contracts that the WebSocket snapshot can reuse.
- `WatchlistSummaryCard`, `WatchlistTable`, `ConnectionStatus`, and `useWatchlist`:
  existing UI consumers and market-closed rendering; adapt their data source without
  changing symbol semantics.
- Existing `backend.shared.persistence.state` storage: retain for configuration, fallback
  snapshots, and health metadata, but not for every incoming tick.
- Existing Compose service boundaries: MT5 gateway, API, worker, and frontend can
  remain independently managed. No new broker or execution service is required.

## Proposed compatibility-preserving architecture

```text
MT5 multi-symbol capture (EA or approved terminal-side source)
  -> persistent localhost TCP receiver in mt5-gateway
  -> validation/normalization
  -> bounded in-memory latest-tick cache
  -> independent WebSocket broadcaster with per-client bounded queues
  -> Next.js centralized market-data connection and subscription store
```

The first implementation slice should add the Python domain primitives without
changing live execution or removing REST polling: normalized tick validation,
out-of-order protection, latest-tick cache, subscription filtering, queue bounds,
and health counters. The next slice can expose a gateway WebSocket endpoint and keep
the existing `/api/watchlist` endpoint as a fallback during rollout.

The MT5 capture mechanism needs a separate decision. The repository currently has
only the archived `research/catalog/LuxAlgoV1.mq5`; it does not contain a generic
multi-symbol market-data EA. A new EA must therefore be an explicitly scoped
integration milestone, not silently inferred from the strategy archive. It must use
`SymbolInfoTick`, preserve `MqlTick.time_msc`, reconnect safely, and document the
multi-symbol event model and backpressure behavior.

The stream must remain independent from the trading worker. Strategy evaluation,
risk checks, order submission, unknown-result reconciliation, and position management
continue to use the existing broker adapters and worker-owned execution path.

## Files expected to change by implementation phase

### Phase 1: Python stream primitives (smallest safe implementation)

- New gateway market-data modules beside
  `backend/brokers/mt5/gateway/` for the normalized tick, cache, subscriptions,
  and metrics.
- Unit tests under `backend/tests/unit/` for valid/invalid, duplicate, out-of-order,
  multi-symbol, stale, and bounded-queue behavior.
- No frontend, worker execution, database schema, or broker order changes.

### Phase 2: Gateway ingress and WebSocket endpoint

- `backend/brokers/mt5/gateway/main.py` and gateway service wiring.
- Gateway Dockerfile/requirements only if a measured dependency is needed.
- Integration tests for initial snapshots, subscription/unsubscription, disconnect,
  slow clients, and reconnect behavior.
- Keep `/v1/quotes` and `/api/watchlist` unchanged for rollback.

### Phase 3: MT5 capture source

- A dedicated, documented MQL5 market-data EA under the approved research/archive
  boundary or an explicitly approved runtime location.
- Gateway connection configuration and health reporting.
- No strategy or order logic in the EA.
- Live integration test only with an explicitly connected demo terminal; no orders.

### Phase 4: Next.js integration

- `frontend/src/hooks/useWatchlist.ts` or a centralized market-data hook/store.
- Existing watchlist/dashboard components and `ConnectionStatus`.
- Frontend tests plus lint, typecheck, and production build.
- REST polling remains as a controlled fallback until stream health is proven.

### Phase 5: Rollout and measurement

- Compose health checks and environment configuration.
- Metrics for last tick, per-symbol staleness, throughput, queue depth, dropped or
  coalesced updates, reconnects, and dispatch duration.
- Benchmark report with actual connected MT5 observations. No synthetic prices may
  be used as proof of live integration.

## Compatibility risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Replacing polling too early hides a stream outage | Keep REST snapshot fallback until health and reconnect tests pass. |
| MT5 `OnTick` does not guarantee events for every symbol | Use a multi-symbol design based on explicit requirements and test symbol coverage. |
| Slow browser blocks ingestion | Per-client bounded queues and latest-value coalescing; never await a client in the receiver. |
| Out-of-order or duplicate ticks corrupt prices | Compare broker timestamp plus sequence/source ordering before cache replacement. |
| Streaming changes execution behavior | Do not feed browser data to strategy execution; worker remains broker/strategy owner. |
| D1 calculation changes existing change percentages | Preserve the current REST response contract and move derived fields only after parity backend.tests. |
| Multiple workers or gateways create conflicting streams | Keep one gateway owner per MT5 terminal and expose explicit health/connection identity. |
| Native MT5 package leaks across boundaries | Preserve the existing import boundary test and gateway-only ownership. |
| Credentials or live orders are exposed during testing | Environment-only credentials; demo/read-only integration first; no order calls. |

## Recommended next milestone

Implement Phase 1 only: tested Python tick normalization, latest-value cache,
subscription registry, bounded client queue policy, and monotonic health metrics.
This is independently testable, does not require a live MT5 terminal, does not
change the existing HTTP path, and establishes the contracts needed for the gateway
WebSocket in the following milestone.

Acceptance criteria for that milestone:

- [ ] Tests fail first for the new tick/cache contracts, then pass after the minimal implementation.
- [ ] Duplicate and out-of-order ticks are handled deterministically.
- [ ] Multiple symbols are isolated in the cache and subscriptions.
- [ ] Slow-client behavior is bounded and observable.
- [ ] No database write occurs in the cache/broadcast path.
- [ ] Existing full regression, architecture, Ruff, mypy, and frontend gates remain green.
- [ ] No live orders are submitted.
