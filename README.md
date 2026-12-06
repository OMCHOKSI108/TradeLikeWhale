# TradeLikeWhale

A modular trading workspace with **one Next.js dashboard**, **one FastAPI API**,
a dedicated trading worker, and a separate research worker.

The default broker is a historical-replay **paper broker**. Starting the stack or
API does not activate trading. This repository is not a claim of profitable results.

## Local development on Ubuntu

Requirements: Docker Engine with Compose v2, approximately 8 GB free RAM, and Node 22
only if running the frontend outside Docker. Python services use Python 3.12 images.

```bash
cp .env.example .env
```

Set these values in your private `.env`:

- `DB_PASSWORD`: a URL-safe random password, for example generated with `openssl rand -hex 24`.
- `JWT_SECRET`: at least 32 random characters; `openssl rand -hex 32` is suitable.
- `ADMIN_EMAIL` and `ADMIN_PASSWORD`: the initial operator login; password length is 12–72 bytes.
- `LOCAL_UID` and `LOCAL_GID`: your `id -u` and `id -g` values if they differ from 1000.

Then start the complete local stack:

```bash
docker compose up -d --build
```

| Service | Address / purpose |
| --- | --- |
| Dashboard | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |
| API readiness | http://localhost:8000/ready |
| Trading worker | Owns paper or gateway execution; starts stopped |
| Research worker | Runs backtests, optimization, and optional model training |
| PostgreSQL / Redis | Internal services; their ports are not published |

A one-shot migration service prepares the database before applications start. The
bootstrap login is created only when both administrator variables are supplied.
Existing users are never silently overwritten. Remove `ADMIN_PASSWORD` after setup.

To permit paper trading, set `TRADING_ENABLED=true` and recreate the trading worker:

```bash
docker compose up -d trading-worker
```

Sign in and explicitly start the engine. Strategy selection alone does not start it.
Paper replay consumes the historical CSVs in `data/`; it does not fetch current prices.
Stops and targets are simulated. Paper fees, financing, and broker-specific contract
specifications are not a substitute for a broker demo-account test.

## Project structure

| Path | Responsibility |
| --- | --- |
| `apps/frontend/` | Single responsive Next.js financial dashboard |
| `apps/api/` | Authentication, configuration, commands, history, and reports |
| `apps/worker/trading/` | Account-owned orchestration and order submission |
| `apps/worker/monitoring/` | Account snapshots and deal synchronization |
| `apps/worker/research/` | Isolated background research jobs |
| `core/strategies/` | Shared, broker-independent signal implementations |
| `core/risk/` | Risk and position-sizing policies |
| `core/execution/` | Execution contracts and activation policy |
| `core/market_data/` | Indicators, data validation, and replay |
| `integrations/paper/` | Simulated broker |
| `integrations/mt5/` | Linux gateway client and isolated Windows terminal adapter |
| `shared/` | Configuration, SQL persistence, messaging, and logging |
| `research/backtesting/` | Preserved ensemble and moving-average backtesting engines |
| `research/optimization/` | Optimization and training code |
| `research/notebooks/` | Original experiments and canonical research export sources |
| `strategies/` | Markdown, defaults, JSON schemas, adapters, and changelogs |
| `data/`, `reports/` | Historical market data and research outputs |
| `infrastructure/` | Docker, dependency sets, and deployment templates |
| `tests/` | Offline unit, regression, API, and worker tests |

`trade.py` is a compatibility launcher for the single API. `run.py` selects a process.
There are no additional Streamlit dashboards or independently maintained backend copies.
The old `/dashboard/positions` route redirects to the maintained positions screen.

## Strategies and research

All five original ensemble presets are preserved with their original configuration
values. Each bundle contains `strategy.md`, `default.json`, `schema.json`,
`implementation.py`, and `changelog.md`. Presets share one signal implementation.
A strategy can generate a signal but cannot contact a broker or submit orders.

The Research page queues backtesting, parameter search, master/portfolio comparison,
and model-training jobs. Reports are downloadable through the authenticated API.
Ordinary research images do not install TensorFlow or PyTorch. To enable LSTM/PPO
training, set `INCLUDE_ML=true`, then rebuild `research-worker`; this increases image
size and resource use. Training never receives terminal credentials.

The ensemble simulator and moving-average simulator remain separate because their
algorithms differ. Historical reports are preserved as research evidence, not live
results. See [strategy provenance](strategies/README.md) and [migration notes](docs/MIGRATION.md).

## MetaTrader 5

The native `MetaTrader5` Python package is isolated from Linux containers. Live mode
uses an authenticated internal gateway running beside an MT5 terminal on Windows.
The gateway supports account/data reads and controlled order mutations. Only the
trading worker calls it; the public API never imports or initializes MT5.

See [MT5 setup](docs/MT5.md). A Wine-based Linux terminal is an optional experiment,
not a dependency of local paper development. No real trades are run by tests or CI.

## Checks

```bash
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
python -m mypy
python -m pytest
python scripts/check_architecture.py
python scripts/export_notebooks.py --check
cd apps/frontend
npm ci
npm run lint -- --max-warnings=0
npm run typecheck
npm run build
```

The 150-line preference and 200-line hard limit apply to handwritten source. Exact,
verified notebook exports are documented generated-file exemptions. There is no
blanket exemption for oversized application code. See [quality rules](docs/QUALITY.md).

GitHub Actions also checks PostgreSQL queue locking, Docker startup in paper mode,
Windows gateway mocks, secrets, dependency vulnerabilities, and container packages.
These checks must pass before deployment; local configuration validation alone does
not prove that images build or that a real broker connection works.

## Deployment and persistence

Deploy `apps/frontend/` as the Vercel project root with server-side `BACKEND_URL`
pointing to your HTTPS API. Keep `NEXT_PUBLIC_API_URL` empty to use same-origin proxying.
Do not put broker credentials or JWT signing keys into frontend environment variables.

For the Docker backend and HTTPS proxy, see [deployment](docs/DEPLOYMENT.md).
PostgreSQL, Redis, and model data use persistent volumes. `data/` and `reports/` are
host-mounted. `docker compose down` retains volumes; `down -v` deletes them.

The previously tracked private key and runtime database were removed from the tracked
tree. A local database backup, when present, is kept under ignored `data/legacy/`.
Historical Git commits still contain previously exposed material. See [security](docs/SECURITY.md).
