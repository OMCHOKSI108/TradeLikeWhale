# MT5 Docker gateway

The gateway is an internal-only service at `http://mt5-gateway:8010`. It is
intended to sit between the trading worker and a MetaTrader 5 terminal running
under Wine. The worker remains paper-only until the account and terminal checks
pass.

## Configuration

Put the following values in the protected, ignored `.env` file (or replace the
Compose interpolation with Docker secrets in the deployment environment):

```dotenv
MT5_LOGIN=20361471
MT5_ACCOUNT_ID=20361471
MT5_SERVER=ZuperioFX-Limited
MT5_PASSWORD=replace-me
MT5_GATEWAY_TOKEN=generate-a-random-token-at-least-32-characters
ALLOW_LIVE_TRADING=false
TRADING_MODE=paper
```

Do not commit `.env`, print it, or put the password in Compose YAML. The
gateway does not publish port 8010 to the host; other Compose services reach it
through Docker DNS as `mt5-gateway:8010`.

## Start and verify

```bash
docker compose build mt5-terminal mt5-gateway
docker compose up -d mt5-terminal mt5-gateway
docker compose ps
docker compose logs -f mt5-terminal mt5-gateway
```

The gateway health check is intentionally red until all of these are verified:

- the terminal and RPyC bridge are running;
- account login and server match the configured identity;
- account trade mode is DEMO;
- balance, equity and currency are available.

Once the bridge is operational, the protected `/diagnostics` endpoint also
checks symbol enumeration and historical candles. It requires:

```http
Authorization: Bearer <MT5_GATEWAY_TOKEN>
```

No order endpoint is enabled by default: `ALLOW_LIVE_TRADING` must remain
`false`, and the existing worker must remain in `paper` mode.

## Runtime compatibility note

The bundled `mt5server.exe` uses Wine's Windows CryptoAPI while its embedded
Python interpreter starts. A prefix that was initialized incompletely can
crash before RPyC starts with:

```text
Fatal Python error: _Py_HashRandomization_Init:
failed to get random numbers to initialize Python
```

The terminal entrypoint now runs `wineboot -u` before starting MT5 and the
image build verifies the CryptoAPI provider registry key. This is a prefix
repair, not a disabled-hash-randomization workaround.

## Troubleshooting

Check the bridge and terminal logs without printing environment values:

```bash
docker compose logs --since=10m mt5-terminal | rg -i 'RPyC|Fatal|PYI|crash|terminal'
docker compose exec mt5-gateway python -c \
  "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8010/readyz').read())"
```

`/healthz` is a liveness probe and returns `{"status": "ok"}` whenever the
gateway process is serving HTTP. `/readyz` performs the terminal identity and
trade-mode check and returns 503 when the terminal is not reachable, which is
the endpoint to use when diagnosing a connection.

If the Wine prefix is replaced, use a new named volume rather than deleting an
existing one until its MT5 history/configuration has been backed up. The
terminal prefix and gateway journal are persisted in the Compose volumes
`mt5_terminal_data_v12` and `mt5_gateway_data`.
