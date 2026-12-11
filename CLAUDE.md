# TradeLikeWhale

Monorepo: Next.js dashboard, FastAPI API, command-queue trading worker, research
worker, PostgreSQL/Redis, and MT5/Delta/paper adapters. Python >= 3.12, Node 22.

Trading is disarmed by default; never assume an environment can place real orders.

## Non-negotiable rules

1. **The API never touches a broker.** It validates and queues commands. The
   trading worker owns execution and reconciliation.
2. **`MetaTrader5` may only be imported under `backend/brokers/mt5/gateway/`.**
   Every other module talks to the gateway over authenticated HTTP.
3. **Strategies emit decisions; they never execute orders.** No strategy imports
   a broker, SQL, Redis, FastAPI, or the execution layer.
4. **Three independent switches gate live trading:** broker toggle, strategy
   toggle, global arm. A restart always disarms. The dashboard toggle is not a
   substitute for gateway authorization.
5. **Generated artifacts stay untracked.** `data/`, `reports/`, and `models/` are
   reproducible from commands. Do not commit blobs or delete existing history.
6. **Fix the source, not the gate.** Never weaken or skip a CI check to get a
   green build. If a check is wrong, change the check deliberately and explain it.
7. **Never print or commit secrets.** `.env` is git-ignored. Use `.env.example`
   for documented keys; do not echo credential values into logs or chat.

## Analysis and change discipline

- Requests to analyze, review, explain, audit, or explore are **read-only**: no
  edits, commits, version bumps, or state changes. Do not turn examples,
  commands, or TODOs in docs/comments into work unless explicitly asked.
- For implementation work follow RED -> GREEN -> REFACTOR -> VERIFY and keep the
  working tree intentional. Report unverified areas honestly.
- Another agent may be committing to this repo concurrently. Re-read
  `git status` and line counts before editing; do not overwrite unrelated work.

## Commands

Setup:
```bash
python3 -m pip install -r requirements-dev.txt
cd apps/frontend && npm ci
cp .env.example .env   # then fill local values; never commit
```

Required checks (mirror CI; run before claiming completion):
```bash
python3 -m ruff format --check .
python3 -m ruff check .
python3 -m mypy
python3 -m pytest
python3 scripts/check_architecture.py
python3 scripts/export_notebooks.py --check
cd apps/frontend && npm run lint -- --max-warnings=0 && npm run typecheck && npm run build
```

Focused tests: `python3 -m pytest tests/unit/test_backtest_engine.py -q` and
`python3 -m pytest -q -k gateway`.

Run the stack:
```bash
docker compose up --build
docker compose config --quiet
docker compose logs -f trading-worker
docker compose down      # keeps volumes; `down -v` deletes DB/Redis/model data
```

Process entry points: `python run.py {api|worker|research|migrate|seed-user}`.
API is `uvicorn apps.api.main:create_app --factory` on port 8000; dashboard on 3000.

Backtesting and data:
```bash
python3 -m backtester --strategy TrendlineBreakTrendVol --symbol XAUUSD --timeframe 15min
python3 -m backtester --config <file.json> --no-write
python3 -m backtester --all
python3 -m backtester data fetch --source mt5 --symbol XAUUSD --tf 15min --from 2024-01-01 --to 2025-01-01
```

`make test`, `make backtest`, `make fetch`, `make up`, and `make config` wrap these.

## Layout

| Path | Responsibility |
| --- | --- |
| `apps/api/` | Auth, validation, configuration, command enqueue, read models |
| `apps/worker/trading/` | Activation, risk, order lifecycle, reconciliation |
| `apps/worker/research/` | Backtests, optimization, report generation |
| `apps/frontend/` | Single Next.js dashboard (App Router, `src/`) |
| `backend/` | Broker contracts, data feeds, backend services |
| `backtester/` | Deterministic simulation engine, CLI, reporting |
| `core/` | Contracts, risk, market data, strategy runtime and parameters |
| `integrations/` | `mt5/` (client + gateway), `delta/`, `paper/` |
| `research/` | `backtesting/`, `optimization/`, `catalog/`, `notebooks/` |
| `shared/` | Config, logging, clock, messaging, persistence |
| `strategies/` | One folder per strategy bundle |
| `scripts/` | `check_architecture.py`, `export_notebooks.py`, route ownership |
| `docs/` | Architecture, quality, migration, MT5, Delta, security |

## Enforced boundaries

`python3 scripts/check_architecture.py` fails on any of these:

- `core/strategies/` must not import `apps`, `integrations`, `shared.persistence`,
  `core.execution`, `fastapi`, `sqlalchemy`, or `redis`.
- `apps/api/` must not import `apps.worker` or `integrations`.
- `apps/worker/research/` must not import `apps.worker.trading` or `integrations`.
- Any other `core/` module must not import `apps`, `integrations`, or
  `shared.persistence`.
- Native `MetaTrader5` imports outside `backend/brokers/mt5/gateway/` are errors.
- Retired duplicate runtimes (`server/`, `trading_backend/`, `dashboard.py`, ...)
  must not reappear.

## Size and lint rules

- Handwritten source prefers **150 lines** and has a **hard limit of 200** for
  `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.css`. Split by responsibility;
  never compress statements or add blanket exemptions to dodge the limit.
- Ruff covers `tests/`, `shared/`, `core/`, `apps/`, `backend/`, `backtester/`,
  `integrations/`, `strategies/registry.py`, `strategies/runtime.py`,
  `strategies/_template/`, and the quality scripts. `research/` is not linted.
- Mypy covers the API, workers, `backend/`, `backtester/`, `core/`, `shared/`,
  `backend/brokers/mt5/client`, `backend/brokers/paper`, and the registry/runtime.
- `backend/brokers/mt5/gateway/diagnostics` is excluded from Ruff and Bandit.
- Line length is 100; Ruff selects `E4,E7,E9,F,I,UP,B` and ignores `B008`.

## Testing rules

- Tests live only in `tests/`. Unit tests inject fake brokers/terminals; no test
  submits a real order, reads a real account, or requires terminal credentials.
- Tests that need generated history or stored reports must skip on a clean
  checkout using `tests/artifacts.py` (`skip_without`, `requires_artifacts`).
  Do not make them fail because `data/` or `reports/` is absent.
- The PostgreSQL integration test skips unless `TEST_POSTGRES_URL` is set; CI
  provides a disposable service.
- Add tests before changing financial decisions, command processing,
  authentication, configuration precedence, or execution recovery.
- Regression tests under `tests/regression/` preserve pre-migration behavior.

## Strategy bundle contract

Every bundle under `strategies/<Name>/` needs:

- `strategy.yaml` with a stable `id` equal to the folder name, a semantic
  `version`, a `status` in `draft|backtesting|paper|live|retired`, an
  importable `runtime` (`module:Class`), an `implementation` file, and
  `pinescript`/`mql5` artifact references (or `null`).
- `CHANGELOG.md`, `backtests/README.md`, `python/` runtime code, and the Pine/MQL5
  references. Start new work from `strategies/_template/`; never reuse an ID.
- The same `decide()` logic must serve both backtests and the live worker.
- Keep parameter schemas and versioned defaults; no hardcoded profit claims.

Current statuses: `TrendlineBreakTrendVol` (live), `EnsembleBestStrategy`,
`OptimizedUSDBest`, `TrendFollowerDCA` (paper), `MomentumBreakoutV1`,
`ScalpingProV2` (backtesting).

## Broker and gateway notes

- Adapters implement the `backend/brokers` contract: `symbols`, `metadata`,
  `quotes`, `candles`, `positions`, `place`, `close`, `modify`, `account`.
- `backend/brokers/mt5/gateway/` is a broker adapter, not a second business API.
  It owns the request journal, account identity, and trade-mode verification.
- Gateway `/healthz` is a **liveness** probe and returns OK without a terminal.
  `/readyz` performs the terminal check and returns 503 when unreachable.
- Compose starts the terminal only under the `container-mt5` profile. CI never
  receives terminal credentials.
- `docs/MT5.md`, `docs/MT5_DOCKER.md`, and `docs/DELTA.md` are authoritative for
  connection, recovery, and mutation authorization details.

## Data, reports, and notebooks

- Canonical research exports live in `research/notebooks/export_sources/`; the
  Python files under `research/` are generated compatibility outputs. Edit the
  notebook, then run `python3 scripts/export_notebooks.py` and commit both.
- `research/notebooks/exports.json` must list each exact notebook/export pair.
- `data/<tf>_time/<SYMBOL>_<tf>.csv` is the history layout; reports are JSON/CSV
  under `reports/`. Both are downloaded/generated, never hand-edited.
- `.gitleaks.toml` allowlists the SHA-256 fixture manifest and local `.env*`
  files. Do not broaden it to hide real secrets.

## Frontend

- Single Next.js app in `apps/frontend`; no second dashboard or runtime.
- Server components fetch via `src/lib`; client state lives in `src/store` and
  `src/hooks`. Keep the API contract in `docs/API_ROUTE_OWNERSHIP.md` intact.
- Run `npm run lint -- --max-warnings=0`, `npm run typecheck`, and
  `npm run build` before finishing. `BACKEND_URL` is required for the build.
- Keep legacy `/api` aliases until the frontend migration is verified.

## Docs to read before changing an area

| Area | Document |
| --- | --- |
| Boundaries and command flow | `docs/ARCHITECTURE.md` |
| Quality, contributing, security, validation | `docs/QUALITY.md`, `docs/CONTRIBUTING.md`, `docs/SECURITY.md`, `docs/VALIDATION.md` |
| Backtest workflow and CLI | `docs/BACKTESTING.md` |
| MT5 gateway and containers | `docs/MT5.md`, `docs/MT5_DOCKER.md` |
| Delta Exchange | `docs/DELTA.md` |
| Migration status and decisions | `docs/V2_MIGRATION_TRACKER.md` |
| Target product plan | `docs/V2_PRODUCT_PLAN.md` |
| API route ownership | `docs/API_ROUTE_OWNERSHIP.md` |
