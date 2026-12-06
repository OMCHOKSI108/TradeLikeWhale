# Deployment

## Local Docker

Copy `.env.example`, supply private credentials, then run:

```bash
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 api trading-worker research-worker
```

Only frontend and API ports are published, bound to localhost. PostgreSQL and Redis
are internal. Initial migrations finish before application services start. Trading
remains stopped after deployment or restart.

The research container runs as `LOCAL_UID:LOCAL_GID` selected at build time. Ensure
host-mounted reports are writable by that identity. A changed UID requires rebuilding
the image; pre-existing model volumes may need ownership adjustment by the operator.

## Vercel frontend

Create or update one Vercel project:

- Root directory: `apps/frontend`.
- Framework: Next.js; install with `npm ci`, build with `npm run build`.
- `BACKEND_URL`: the backend HTTPS URL; configure before building.
- `NEXT_PUBLIC_API_URL`: leave empty so browser calls use the Next.js proxy.
- Broker credentials, database passwords, and JWT secrets do not belong here.

Local Docker uses a standalone Next.js image. The native Vercel deployment does not
require that image or a continuously running worker inside Vercel.

## Backend VPS

Set `ENVIRONMENT=production`, a strong `JWT_SECRET`, database credentials,
`CORS_ORIGINS` for the frontend domain, and `API_DOMAIN`. Point the domain's DNS to the
VPS. Configure firewall access for HTTPS and administrative access only.

```bash
docker compose -f docker-compose.yml -f infrastructure/compose.production.yml up -d --build
```

The override enables a Caddy HTTPS proxy and leaves the frontend to Vercel. The public
API remains broker-independent. Keep the gateway reachable only over a private network
or authenticated TLS. Do not publish PostgreSQL, Redis, or the terminal gateway openly.

The optional systemd unit is a template for `/opt/tradelikewhale`; install and enable it
only on the intended host. CI builds and tests images but does not deploy or activate
trading automatically.

## Backups and upgrades

Back up PostgreSQL with `pg_dump`, the gateway journal, `reports/`, and model volumes.
Test restoring them into an isolated environment. Keep backups outside this checkout.
The initial schema bootstrap records revision 1 and refuses unknown revision numbers.
Future schema changes require reviewed numbered migrations, not silent model changes.
Legacy SQLite data is not automatically imported into a live database.

A successful image build is not a broker certification. Before enabling live mode,
validate gateway connectivity, account identity, symbol metadata, fills, rejected
orders, disconnects, and recovery on a broker demo account under operator control.
