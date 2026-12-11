# Local real-account runbook

This runbook assumes the Docker worker can reach the authenticated MT5 gateway
at `MT5_GATEWAY_URL`.

## Docker host

```bash
cd /home/omchoksi/workspace/trade/tradelikewhale
cp .env.example .env
openssl rand -hex 32
openssl rand -hex 24
docker compose up -d --build
docker compose ps
docker compose logs -f trading-worker
```

Set the generated values as `JWT_SECRET` and `DB_PASSWORD`, then set the real
gateway URL, gateway token, and account ID in `.env`. The gateway token must match
the private gateway host and must be at least 32 characters.

## Gateway host

Install the gateway requirements next to the MT5 terminal, set the private
`MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, `MT5_ACCOUNT_ID`, `MT5_GATEWAY_TOKEN`,
and `ALLOW_LIVE_TRADING=true` values, then start:

```powershell
python -m pip install -r infrastructure/requirements/gateway.txt
python -m uvicorn backend.brokers.mt5.gateway.main:create_app --factory --host 0.0.0.0 --port 8010
```

Restrict port 8010 to the Docker host or private network. Do not expose it to the
public internet.

## Dashboard

1. Open http://localhost:3000.
2. Sign in with the configured administrator account.
3. Confirm the real MT5 account and symbol names.
4. Set `Trade: ENABLED` and save the configuration.
5. Press Start only after checking the gateway and terminal logs.

To stop execution, press Stop, set `Trade: DISABLED`, and use the gateway or MT5
terminal as the independent emergency control.
