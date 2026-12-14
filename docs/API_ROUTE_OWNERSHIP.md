# API Route Ownership Inventory

This is the Phase 1 compatibility inventory for the current API. It records the
existing owner before any `/api` namespace migration or alias removal. The
machine-checked ownership map is in `backend/scripts/route_ownership.py`; its test covers
every route in `backend/tests/fixtures/api_routes.json`.

| Route family | Current owner | Migration note |
| --- | --- | --- |
| `/token` | `backend.api.auth` | Preserve login contract during auth-service extraction. |
| `/control`, `/config`, `/api/control`, `/api/config`, `/api/commands/*` | `backend.api.routes.control` | Commands are queued; API must not execute brokers. |
| `/health`, `/ready`, `/stats`, `/api/health`, `/api/ready`, `/api/stats`, `/risk/*`, `/api/risk/*`, `/api/strategy/active` | `backend.api.routes.status` | Keep readiness broker-independent. |
| `/symbols*`, `/api/symbols*` | `backend.api.routes.symbols` | `/symbols/search` is a compatibility alias. |
| `/watchlist*`, `/api/watchlist*` | `backend.api.routes.watchlist` | Preserve source/watchlist behavior. |
| `/strategies*`, `/api/strategies*` | `backend.api.routes.strategies` | Preserve selection, toggles, params, source, and backtest metadata. |
| `/deployment*`, `/api/deployment*` | `backend.api.routes.deployment` | Preserve start/stop/flatten queue semantics. |
| `/trade/*`, `/api/trades*`, `/emergency-stop*` | `backend.api.routes.positions` | Legacy and `/api` aliases remain until frontend migration is verified. |
| `/api/history/*` | `backend.api.routes.history` | Preserve history and CSV export contracts. |
| `/api/notifications*` | `backend.api.routes.notifications` | Preserve notification and settings features. |
| `/research/*`, `/api/research*`, `/reports*`, `/api/reports*` | `backend.api.routes.research` | Preserve research job and stored-report access. |

No endpoint was removed or renamed in this inventory slice.
