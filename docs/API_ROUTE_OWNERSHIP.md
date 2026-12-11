# API Route Ownership Inventory

This is the Phase 1 compatibility inventory for the current API. It records the
existing owner before any `/api` namespace migration or alias removal. The
machine-checked ownership map is in `scripts/route_ownership.py`; its test covers
every route in `tests/fixtures/api_routes.json`.

| Route family | Current owner | Migration note |
| --- | --- | --- |
| `/token` | `apps.api.auth` | Preserve login contract during auth-service extraction. |
| `/control`, `/config`, `/api/control`, `/api/config`, `/api/commands/*` | `apps.api.routes.control` | Commands are queued; API must not execute brokers. |
| `/health`, `/ready`, `/stats`, `/api/health`, `/api/ready`, `/api/stats`, `/risk/*`, `/api/risk/*`, `/api/strategy/active` | `apps.api.routes.status` | Keep readiness broker-independent. |
| `/symbols*`, `/api/symbols*` | `apps.api.routes.symbols` | `/symbols/search` is a compatibility alias. |
| `/watchlist*`, `/api/watchlist*` | `apps.api.routes.watchlist` | Preserve source/watchlist behavior. |
| `/strategies*`, `/api/strategies*` | `apps.api.routes.strategies` | Preserve selection, toggles, params, source, and backtest metadata. |
| `/deployment*`, `/api/deployment*` | `apps.api.routes.deployment` | Preserve start/stop/flatten queue semantics. |
| `/trade/*`, `/api/trades*`, `/emergency-stop*` | `apps.api.routes.positions` | Legacy and `/api` aliases remain until frontend migration is verified. |
| `/api/history/*` | `apps.api.routes.history` | Preserve history and CSV export contracts. |
| `/api/notifications*` | `apps.api.routes.notifications` | Preserve notification and settings features. |
| `/research/*`, `/api/research*`, `/reports*`, `/api/reports*` | `apps.api.routes.research` | Preserve research job and stored-report access. |

No endpoint was removed or renamed in this inventory slice.
