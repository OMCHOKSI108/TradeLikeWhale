# TradeLikeWhale

TradeLikeWhale is a trading workspace with a Next.js dashboard, FastAPI API,
account-owned trading worker, research worker, PostgreSQL, Redis, and broker
integrations for MT5 and Delta Exchange.

This deployment supports paper trading, MT5 execution, and Delta Exchange execution. Trading is stopped
by default and requires all of these actions:

1. Configure and connect the MT5 gateway to the intended account.
2. Set `ALLOW_LIVE_TRADING=true` on the gateway host.
3. In the dashboard, save `Trade: ENABLED` and confirm the real MT5 account.
4. Press the explicit Start command.

The UI toggle is not a substitute for the gateway authorization. Keep both
controls independent so a dashboard mistake cannot by itself place an order.

## Architecture

```text
Browser
  -> Next.js dashboard
  -> FastAPI API -> PostgreSQL and Redis
  -> trading worker -> authenticated MT5 gateway -> MT5 terminal -> broker account
                       \-> request journal and reconciliation
```

The Docker worker contains strategy and risk logic but does not contain terminal
login credentials or the native MT5 SDK. The gateway is the only process allowed
to load the MT5 SDK and submit broker mutations. It must run next to the terminal
on Windows, or on a separately validated Wine host. The official Python integration
communicates with a running terminal process; this repository does not claim that a
plain Linux container can replace the terminal.

The API never submits orders. The worker owns execution leases, activation state,
risk limits, idempotency, and reconciliation. Unknown broker outcomes are not
blindly retried. The gateway journal must be backed up with the database.

## Delta Exchange

Set `TRADING_MODE=live`, `TRADING_PROVIDER=delta`, and configure
`DELTA_API_URL`, `DELTA_API_KEY`, `DELTA_API_SECRET`, and `DELTA_ACCOUNT_ID`.
Delta symbols are product symbols such as `BTCUSD`; order volume is an integer
number of contracts, so configure the strategy lot size accordingly. Delta API
keys must have Trading permission and an IP whitelist. Keep
`ALLOW_LIVE_TRADING=false` until the account, product, contract size, and
protective-order behavior have been verified on Delta's demo environment.

## Requirements

- Docker Engine with Compose v2
- A reachable MT5 terminal and gateway host
- A real broker account and its exact MT5 server name
- At least 8 GB free memory for the full local stack

## Configuration

Create the local environment file:

```bash
cp .env.example .env
```

Set database, JWT, administrator, gateway URL, gateway token, and MT5 account ID
values in `.env`. Put `MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, `MT5_PATH`,
`MT5_JOURNAL`, and `ALLOW_LIVE_TRADING` in the private environment used by the
gateway host. Do not put terminal passwords in the frontend or commit `.env`.

The gateway token must be at least 32 random characters. The account ID configured
for the worker must match the account returned by the terminal. The worker and
gateway both verify the account before trading.

## Run locally

Start the Docker services:

```bash
docker compose up -d --build
```

Open:

- Dashboard: http://localhost:3000
- API documentation: http://localhost:8000/docs
- Readiness: http://localhost:8000/ready

Before enabling Trade, verify the gateway host, terminal login, account ID, server,
symbol suffixes, and broker permissions. Start with the smallest permitted lot size.
Never test a new integration on an account whose balance you cannot afford to lose.

## Useful commands

```bash
docker compose ps
docker compose logs -f trading-worker
docker compose logs -f api
docker compose down
```

`docker compose down` keeps named volumes. `docker compose down -v` deletes the
database, Redis, and model volumes.

## Checks

```bash
python3 -m ruff check .
python3 -m pytest
python3 scripts/check_architecture.py
cd apps/frontend
npm ci
npm run lint -- --max-warnings=0
npm run typecheck
npm run build
```

No automated test submits a real broker order. Gateway connectivity and real-account
behavior must be verified separately with the terminal and gateway logs.

## MT5 gateway

Read [docs/MT5.md](docs/MT5.md) for gateway installation, private networking,
credentials, mutation authorization, and recovery procedures. The gateway should
not be exposed to the public internet. Use a private network or authenticated TLS
proxy.
