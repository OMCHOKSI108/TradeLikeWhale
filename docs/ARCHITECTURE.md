# TradeLikeWhale architecture

Status: migration foundation. Existing runtime remains in its original locations.
Do not interpret the new contracts or settings as an already connected execution engine.

## Authoritative destinations

| Destination | Responsibility |
| --- | --- |
| apps/frontend | The single Next.js dashboard |
| apps/api | The single public FastAPI application |
| apps/worker | Trading, monitoring, and research process entry points |
| core/strategies | Broker-independent signal generation |
| core/risk | Risk checks and position sizing |
| core/execution | Order lifecycle and duplicate prevention |
| core/market_data | Candle validation and market-data contracts |
| core/contracts | Shared immutable domain messages |
| integrations/mt5 | Gateway client and isolated Windows terminal gateway |
| integrations/paper | Paper execution adapter |
| shared | Settings, persistence, messaging, and logging |
| research/backtesting | Preserved backtest implementations |
| research/optimization | Parameter search and model training |
| research/notebooks | Original notebooks and experimental code |
| strategies | Versioned defaults, JSON schemas, documentation, thin implementation adapters |

Use `shared`, not `platform`, because `platform` shadows a Python standard-library module.
Do not add a second web dashboard. Streamlit analysis interfaces will be retired after
their capabilities are available through the primary dashboard or research jobs.
Preserve their engines and results; do not delete unique behavior to remove duplication.

## Execution ownership

The API authenticates and persists commands. A worker owns the account execution lease.
Strategies generate signals, risk checks approve intents, execution submits approved
orders, and broker adapters return accepted, rejected, or unknown outcomes.
Unknown outcomes require reconciliation before resubmission. Redis delivery is not
an exactly-once guarantee. Persist command IDs and broker outcomes in PostgreSQL.

Only `integrations/mt5/gateway` may import the native MetaTrader5 package after migration.
The gateway is an internal terminal adapter, not a second public application backend.
The default Ubuntu stack uses paper execution and local historical replay.
Live broker credentials belong only to the gateway process.

Worker startup is stopped even if deployment allows trading. Activation requires an
explicit command. Strategy selection must not activate trading. Live mode additionally
requires live permission and a matching configured broker account.

## Performance and responsiveness

Keep broker I/O, training, optimization, and indicator calculations off API request paths.
Separate trading and research queues; research cannot consume trading-worker capacity.
Evaluate each symbol/timeframe once per closed candle, reuse prepared data, and process
only incremental updates where equivalence tests establish identical output.
Bound API pagination and dashboard polling. Avoid repeated full-history MT5 fetches.
Measure signal-to-submit latency, gateway latency, queue age, stale data, API response
times, and render behavior before making any execution-speed claim.

## Preservation

Five existing presets configure the shared ensemble; names do not establish independent
algorithms. Preserve signal thresholds, fixed-lot behavior, and configuration precedence
until separate behavior changes are explicitly tested and documented.
Backtest/live discrepancies are recorded rather than silently normalized.

