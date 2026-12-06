# Architecture

TradeLikeWhale is a modular monorepo with three application process roles and one
frontend: public API, trading worker, and research worker. PostgreSQL owns durable
state. Redis supplies best-effort wakeups; losing Redis does not lose commands.

## Boundaries

| Layer | Owns | Forbidden dependencies |
| --- | --- | --- |
| API | Authentication, validation, configuration, command enqueue, read models | Workers and broker integrations |
| Strategy | Data-to-signal calculations | API, broker, SQL, Redis, and execution |
| Risk | Order validation, exposure policy, sizing calculations | Broker calls |
| Trading worker | Activation, risk checks, order lifecycle, reconciliation, monitoring | Research execution on its thread |
| Research worker | Backtesting, optimization, optional training | Live broker integrations |
| Gateway | Native terminal calls, request journal, account identity | Strategy decisions |

The isolated terminal gateway is a broker adapter, not a second public business API.
Only its package imports MetaTrader5. The default Linux images do not install it.

## Command flow

1. The dashboard sends an authenticated operation, optionally with an idempotency key.
2. The API validates it and persists a command in PostgreSQL.
3. A worker claims commands with row locking and `SKIP LOCKED` on PostgreSQL.
4. Worker activation is checked independently of the deployment permission flags.
5. Strategies calculate closed-candle signals; risk validates the resulting intent.
6. The worker journals the intent before submission. Unknown outcomes stop execution.
7. Snapshots and closed deals populate the API read models.

The API returns 202 for queued operations. The frontend waits for command status rather
than treating queue acceptance as a successful broker fill. Emergency stop has queue
priority, disables execution before attempting closure, and reports failures.

## Execution ownership and restart

Run one trading worker per deployment/account. Its database account lease prevents a
second process from acquiring execution ownership. Startup always resets activation to
stopped. Deployment flags permit activation; they do not activate a worker themselves.
A worker restart does not resume a previous live session automatically.

Gateway request IDs are persisted separately on the terminal host. A timeout is an
unknown outcome, not permission to resend an order. The worker and gateway reconcile
known IDs before any retry; they do not claim exactly-once network delivery.

## Preserved strategy behavior

The shared ensemble preserves the original signal votes, strict threshold comparisons,
ADX gating, and optional AI-input interface. Fixed-lot execution remains the default.
LSTM and PPO training are available in the optional research runtime; their predictions
are not silently added to live signal generation.

Parameters resolve from defaults, historical optimized parameters, the selected
per-symbol preset, global dashboard overrides, and symbol overrides. Selecting a
preset is separate from starting execution. Existing preset names remain stable.

## Data, performance, and responsiveness

Research has its own process, memory limit, and queue. Blocking SQL handlers use the
API thread pool. The dashboard shares query caching, polls bounded read models, and
supports small screens, keyboard navigation, and reduced motion.

The worker gates expensive indicator calculation by closed-candle timestamp. API
readiness checks SQL without touching a broker. Snapshot timestamps distinguish stale
worker data from a healthy HTTP server. No measured latency or HFT capability is claimed.

SQL timestamp columns preserve the legacy UTC-naive schema; API snapshot timestamps
are explicit UTC. Paper mode is historical replay with simplified execution costs.
Research engines retain their own documented simulation assumptions. Data, reports,
and broker acknowledgments must not be confused with each other.
