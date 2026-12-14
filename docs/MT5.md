# MetaTrader integration

The official Python package communicates with a local terminal and is distributed as
Windows wheels. The documented Linux terminal installation uses Wine; that is not
native Linux Python package support.

References:
- https://www.mql5.com/en/docs/python_metatrader5
- https://www.metatrader5.com/en/terminal/help/start_advanced/install_linux
- https://pypi.org/project/MetaTrader5/

## Supported architecture

Docker runs the frontend, API, trading worker, PostgreSQL, and Redis. A gateway host
runs the MT5 terminal and `backend/brokers/mt5/gateway`. The Docker worker talks to the
gateway over private connectivity. The gateway has no strategy or dashboard.

On Windows, install Python 3.12, the broker's terminal, and this repository. Then:

```powershell
python -m pip install -r infrastructure/requirements/gateway.txt
```

Supply the gateway process environment using your service manager:
`MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, optional `MT5_PATH`, `MT5_ACCOUNT_ID`,
`MT5_GATEWAY_TOKEN` (32+ random characters), `MT5_JOURNAL`, and
`ALLOW_LIVE_TRADING=true`. Never commit these values or put terminal credentials in
the frontend environment.
The account ID must match the terminal's actual account. Gateway mutations default to
disabled, even when the terminal is already logged in.

Start the internal adapter bound to the intended private interface:

```powershell
python -m uvicorn backend.brokers.mt5.gateway.main:create_app --factory --host 127.0.0.1 --port 8010
```

Expose that localhost service only through an authenticated TLS proxy or private
network tunnel. Set the Linux worker's `MT5_GATEWAY_URL`, `MT5_GATEWAY_TOKEN`, and
`MT5_ACCOUNT_ID`. Native login credentials remain on the terminal host.

The frontend configuration must show `Account Mode: Real MT5 account` and `Trade:
ENABLED`. The worker still requires the explicit Start command, and the gateway must
have `ALLOW_LIVE_TRADING=true`. These are independent controls; changing the UI
toggle alone does not authorize the gateway.

## Recovery

The gateway persists request IDs and signatures before calling `order_send`. Unknown
outcomes remain unknown until matched to terminal history. Duplicate IDs cannot carry
a different order payload. Partial fills and ambiguous failures are not blindly retried.
Back up the gateway's SQLite journal; deleting it destroys submission history.

Manual diagnostic scripts are under `gateway/diagnostics`. They are not test modules
or background services; some can place orders. They are excluded from automated test
discovery. No terminal or real trade was used to validate this refactor.

Wine-based gateways may be evaluated later behind the same interface. They are not
part of default Compose startup and have not been certified by these offline backend.tests.
