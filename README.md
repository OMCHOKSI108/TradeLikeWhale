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

## Screenshots

### Trading dashboard

![TradeLikeWhale trading dashboard](docs/dashboard.png)

Engine status, daily P&L, account equity, active trades, risk status, and the
strategy overview for the running paper/live runtime.

### Strategy backtest report

![Optimized Ensemble strategy report](docs/BTCUSD.png)

TradingView strategy report for the optimized ensemble backtest: equity curve,
drawdown, trade count, win rate, and profit factor. Backtest results are
historical simulations, not live performance.

<details>
<summary><strong>Research charts</strong> — 18 tracked plots from <code>research/notebooks/experiments</code></summary>

**Data overviews**

<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/%5ENSEI_data_overview.png" alt="NIFTY data overview" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/AAPL_data_overview.png" alt="AAPL data overview" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/GOOGL_data_overview.png" alt="GOOGL data overview" width="32%">
</p>
<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/NVDA_data_overview.png" alt="NVDA data overview" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/QQQ_data_overview.png" alt="QQQ data overview" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/nifty5m_price_overview.png" alt="NIFTY 5-minute price overview" width="32%">
</p>

**Strategy performance**

<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/nifty_bigmove_analysis.png" alt="NIFTY big-move analysis" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/nifty_bigmove_followthrough.png" alt="NIFTY big-move follow-through" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/nifty_bigmove_heatmap.png" alt="NIFTY big-move heatmap" width="32%">
</p>
<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/LeveragedForTheLongRun_cumulative_pnl.png" alt="Leveraged for the Long Run cumulative P&amp;L" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/LeveragedForTheLongRun_equity_curves.png" alt="Leveraged for the Long Run equity curves" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/LeveragedForTheLongRun_trade_pnl_distribution.png" alt="Leveraged for the Long Run trade P&amp;L distribution" width="32%">
</p>
<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/MomentumVolatilityStrategy_cumulative_pnl.png" alt="Momentum Volatility Strategy cumulative P&amp;L" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/MomentumVolatilityStrategy_equity_curves.png" alt="Momentum Volatility Strategy equity curves" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/MomentumVolatilityStrategy_trade_pnl_distribution.png" alt="Momentum Volatility Strategy trade P&amp;L distribution" width="32%">
</p>

**Outcome comparisons**

<p>
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/outcome_return_comparison.png" alt="Outcome return comparison" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/outcome_sharpe_drawdown.png" alt="Outcome Sharpe and drawdown" width="32%">
  <img src="research/notebooks/experiments/AlgorithmicStrategies/plots/outcome_winrate_trades.png" alt="Outcome win rate and trade count" width="32%">
</p>

</details>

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
python3 backend/scripts/check_architecture.py
cd frontend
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

## Contributors

- [OM CHOKSI](https://github.com/OMCHOKSI108) — project owner and maintainer
- [OpenCode](https://opencode.ai) — AI coding agent for implementation, refactors,
  tests, documentation, and CI maintenance
