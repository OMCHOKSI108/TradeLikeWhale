# TradeLikeWhale v2 — Final Product Plan

Prepared for Om · December 11, 2026 · Based on PROJECT\_STRUCTURE\_AUDIT.md (commit 070cc03)

## 1. What we are building

TradeLikeWhale v2 is a renovation, not a rewrite. The runtime design that already works stays: the API queues commands, the trading worker executes, and only the MT5 gateway touches MetaTrader5. What changes is the house around it. Every strategy gets exactly one home, the backend becomes a set of small services, data and reports leave git, and one CLI command can re-backtest any strategy on any timeframe and produce a validated markdown report.

The product has five parts: a **Strategies library** (Pine, Python and MQL5 versions of each strategy plus a YAML spec and its backtest reports), a **Backtest engine** (a dedicated, tested Python package with a CLI), a **Backend** (FastAPI API, trading worker, data gatherers, MT5 gateway, Delta broker), a **Frontend dashboard** (Next.js control panel), and a **Data store** (CSV candles by source, symbol and timeframe).

Guiding rules:

1. One concept, one folder. If you ask "where is strategy X?", there is one answer.
2. The Python file in a strategy folder is the code that runs. The backtester and the live worker import the same `decide()` function, so a backtest result describes what will trade live.
3. Brokers are plugins behind one interface. MT5 and Delta differ only inside their adapter folder.
4. Nothing trades unless three switches are on: broker toggle, strategy toggle, and the global arm switch. A restart always disarms.
5. Generated things (data, reports, models) are reproducible from commands, not committed blobs.

## 2. Final repository layout

```text
tradelikewhale/
├── strategies/                      # THE single home for every strategy
│   ├── _template/                   # copy this to start a new strategy
│   ├── trendline_break_trend_vol/
│   │   ├── strategy.yaml            # spec: entry, exit, params, symbols, timeframes
│   │   ├── python/
│   │   │   └── strategy_v1.py       # runtime + backtest code (implements Strategy protocol)
│   │   ├── pinescript/
│   │   │   └── strategy_v1.pine     # TradingView reference / visual check
│   │   ├── mql5/
│   │   │   └── strategy_v1.mq5      # MT5 Strategy Tester reference
│   │   ├── CHANGELOG.md
│   │   └── backtests/
│   │       └── 2026-12-11_1530/     # one folder per run (datetime)
│   │           ├── SUMMARY.md       # cross-timeframe summary + parity verdict
│   │           ├── XAUUSD_15m.md
│   │           ├── XAUUSD_1h.md
│   │           ├── BTCUSD_1h.md
│   │           ├── run.json         # exact params, data hashes, git commit, engine version
│   │           └── trades/          # per-timeframe trade CSVs + equity CSVs (gitignored)
│   ├── ensemble/
│   ├── pdhl/
│   ├── ma_atr/
│   └── registry.py                  # auto-discovers strategies/*/strategy.yaml
│
├── backtester/                      # dedicated, tested backtest engine (pure Python)
│   ├── engine.py                    # bar-by-bar simulation loop
│   ├── fills.py                     # entry/TP/SL fill rules, spread, slippage, commission
│   ├── metrics.py                   # win rate, PF, expectancy, max DD, Sharpe, R-multiples
│   ├── parity.py                    # compares Python trades vs MT5 Strategy Tester export
│   ├── report.py                    # writes timeframe .md files + SUMMARY.md
│   ├── cli.py                       # `tlw backtest ...`
│   └── backend/tests/                       # golden-file tests, known-answer tests
│
├── backend/
│   ├── api/                         # FastAPI app (thin routes, all under /api)
│   │   ├── main.py
│   │   ├── deps.py                  # auth dependency, db session, settings
│   │   └── routes/
│   │       ├── auth.py
│   │       ├── watchlist.py
│   │       ├── trading.py           # toggles, arm/disarm, emergency stop
│   │       ├── trades.py            # positions, history, close, modify
│   │       ├── strategies.py        # list, detail, toggle, params
│   │       ├── market_data.py       # candles, source selection
│   │       └── backtests.py         # list/read reports, enqueue run
│   ├── services/                    # business logic, no HTTP, no SQL strings
│   │   ├── auth_service.py
│   │   ├── watchlist_service.py
│   │   ├── trade_service.py         # build OrderIntent(entry, TP, SL) → enqueue
│   │   ├── strategy_service.py
│   │   ├── market_data_service.py
│   │   └── backtest_service.py
│   ├── worker/
│   │   ├── trading/                 # tick loop: evaluate → risk → submit → manage
│   │   └── research/                # runs backtest jobs from the queue
│   ├── brokers/                     # one interface, one folder per broker
│   │   ├── base.py                  # Broker protocol + Order/Position/Fill models
│   │   ├── paper/
│   │   ├── delta/
│   │   │   ├── broker.py            # place/close/modify via REST
│   │   │   ├── symbols.py           # product ids, contract sizes, tick sizes
│   │   │   └── auth.py              # HMAC signing from .env keys
│   │   └── mt5/
│   │       ├── client.py            # HTTP client to the gateway
│   │       └── gateway/             # separate Windows service; ONLY place importing MetaTrader5
│   ├── data_feeds/                  # data gatherers, same output format
│   │   ├── base.py                  # Candle schema + DataFeed protocol
│   │   ├── mt5_feed.py
│   │   └── delta_feed.py
│   ├── core/                        # shared domain logic
│   │   ├── contracts.py             # OrderIntent, Signal, Candle, Timeframe enums
│   │   ├── risk.py                  # sizing, max loss, max open trades, spread guard
│   │   ├── activation.py            # ActivationGate
│   │   └── indicators/              # reusable indicator functions (ATR, FVG, swings...)
│   └── platform/                    # config, db, migrations, commands queue, lease, logging
│       ├── settings.py              # pydantic-settings, reads .env, fails fast
│       ├── db.py
│       ├── migrations/
│       └── logging.py
│
├── frontend/                        # Next.js dashboard
│   └── src/app/(dashboard)/
│       ├── overview/  trading/  strategies/  watchlist/  trades/  backtests/  settings/
│
├── data/                            # gitignored, regenerated by `tlw data fetch`
│   ├── mt5/XAUUSD/{M15,H1,H4,D1}.csv
│   └── delta/BTCUSD/{15m,1h,4h,1d}.csv
│
├── research/                        # notebooks + archive (not imported by the app)
│   ├── notebooks/
│   └── catalog/                     # the old strategies/research ideas
├── infra/
│   ├── docker/                      # api, worker, frontend, gateway Dockerfiles
│   ├── compose.yml
│   ├── compose.dev.yml
│   └── requirements/
├── backend/tests/                           # unit/ integration/ live_smoke/ contract fixtures
├── scripts/                         # check_architecture.py, fetch helpers
├── docs/
├── .env.example
├── pyproject.toml                   # also defines the `tlw` CLI entry point
└── Makefile
```

What disappears: `pinescripts/`, `mql5_scripts/`, `core/strategies/*/implementation.py`, stub `strategies/<Name>/implementation.py`, `research/backtesting/` (merged into `backtester/` and each strategy's `python/`), `reports/` and the hidden `reports/startegy.json`, `trade.py`, the retired frontend Backtest Lab, and all unprefixed API URLs.

## 3. The strategy package

### 3.1 strategy.yaml (the spec)

The YAML is the human-readable contract. Entry and exit conditions are written in plain language for you, and parameters are machine-readable for the code. The Python implementation must match it; a test checks that every parameter in the YAML is used by the Python code and vice versa.

```yaml
id: trendline_break_trend_vol
name: Trendline Break + Trend/Volume Filter
version: 1.2.0
status: live            # draft | backtesting | paper | live | retired
implementation: python/strategy_v1.py
references:
  pine: pinescript/strategy_v1.pine
  mql5: mql5/strategy_v1.mq5

markets:
  - { broker: mt5,   symbol: XAUUSD, timeframes: [M15, H1] }
  - { broker: delta, symbol: BTCUSD, timeframes: [1h] }

entry:
  long:
    - Close breaks above the most recent down-trendline (pivot length = pivot_len)
    - EMA(trend_len) slope is positive
    - Volume > SMA(volume, vol_len) * vol_mult
  short:
    - Mirror of long

exit:
  stop_loss: Below the breakout swing low, minimum atr_sl_mult * ATR(atr_len)
  take_profit: rr * risk distance
  management:
    breakeven_at_r: 1.0
    trailing: false
  time_exit_bars: null

params:
  pivot_len:   { default: 14,  min: 5,   max: 50,  type: int }
  trend_len:   { default: 200, min: 50,  max: 400, type: int }
  vol_len:     { default: 20,  type: int }
  vol_mult:    { default: 1.5, type: float }
  atr_len:     { default: 14,  type: int }
  atr_sl_mult: { default: 1.0, type: float }
  rr:          { default: 2.0, type: float }

overrides:               # per-symbol param overrides, replaces the hidden startegy.json
  XAUUSD: { rr: 2.5 }
  BTCUSD: { rr: 1.8, vol_mult: 1.3 }

risk:
  risk_per_trade_pct: 0.5
  max_open_positions: 1
```

Parameter precedence becomes explicit and documented in one place: YAML `params.default` → YAML `overrides[symbol]` → database overrides set from the dashboard. Nothing else.

### 3.2 The Python contract

Every `python/strategy_vN.py` implements one small protocol. It receives closed candles and returns a signal or nothing. It never talks to a broker, the database, or the network. That purity is what lets the same function run in the backtester and in the live worker.

```python
class Strategy(Protocol):
    spec: StrategySpec                       # loaded from strategy.yaml
    def warmup_bars(self) -> int: ...
    def decide(self, candles: CandleFrame, params: Params) -> Signal | None: ...

@dataclass(frozen=True)
class Signal:
    side: Literal["long", "short"]
    entry: float            # limit price, or close for market
    stop_loss: float
    take_profit: float
    order_type: Literal["market", "limit", "stop"] = "market"
    reason: str = ""        # human-readable, shown in the dashboard and reports
```

The registry discovers `strategies/*/strategy.yaml`, imports the file named in `implementation`, and checks it satisfies the protocol. Adding a strategy means copying `_template/`, and nothing else needs editing; the hand-written `if name == ...` dispatch in `live.py` goes away.

### 3.3 Pine and MQL5 roles

Pine Script is the visual reference: you eyeball it on TradingView to confirm signals look right. MQL5 is the independent check: run it in the MT5 Strategy Tester, export the trade list, and the backtester's parity step compares it to the Python trades. Neither is executed by the platform. Each keeps the same version suffix as the Python file (`strategy_v1.pine`, `strategy_v1.py`, `strategy_v1.mq5`) so a version bump touches all three on purpose.

## 4. Backtest engine and CLI

### 4.1 One command

```bash
# backtest one strategy on every market/timeframe listed in its YAML
tlw backtest trendline_break_trend_vol

# narrow it
tlw backtest trendline_break_trend_vol --symbol XAUUSD --tf H1 --from 2023-01-01 --to 2026-12-01

# include MT5 parity check against a Strategy Tester export
tlw backtest trendline_break_trend_vol --mt5-report path/to/tester_report.html

# re-run everything (the "renovation check")
tlw backtest --all

# data
tlw data fetch --source mt5 --symbol XAUUSD --tf H1 --from 2020-01-01
tlw data fetch --source delta --symbol BTCUSD --tf 1h
```

Each run creates `strategies/<id>/backtests/<YYYY-MM-DD_HHMM>/` containing one markdown file per symbol+timeframe, a `SUMMARY.md`, and `run.json` (git commit, engine version, parameter values, SHA-256 of every data file used). Markdown reports are committed; trade and equity CSVs are gitignored because `run.json` makes them reproducible.

### 4.2 Engine rules (so results are trustworthy)

The engine evaluates on closed bars only and fills on the next bar's open for market orders, which removes look-ahead bias. When SL and TP are both touched inside one bar, it assumes the worse outcome (SL first) unless lower-timeframe data is available to resolve the order. Spread, commission and slippage come from a per-broker cost profile (`backtester/costs.yaml`), so XAUUSD on MT5 and BTCUSD on Delta are each charged realistically. Position sizing uses the same `core/risk.py` the live worker uses.

### 4.3 Report format (per timeframe file)

Each `XAUUSD_H1.md` contains: run header (strategy version, params, data range, bars, cost profile); headline metrics (net P&L, trades, win rate, profit factor, expectancy in R, max drawdown, Sharpe, average holding time); monthly returns table; long vs short breakdown; the parity section (Python vs MT5 trade count, matched trades, entry/exit price differences, P&L difference, and a PASS/WARN/FAIL verdict); and the ten largest wins and losses with their `reason` strings.

`SUMMARY.md` puts all timeframes side by side and flags the best timeframe per symbol.

### 4.4 Parity validation (Python vs MT5)

Trades are matched by side and entry time (within one bar). Default tolerances: trade count within 2%, matched entry price within 2 ticks, net P&L within 3%. Outside that, the report shows WARN or FAIL and lists unmatched trades, which almost always point to a data difference (broker candle timezone, gaps) or a logic difference between the `.py` and `.mq5` versions. Tolerances live in `backtester/parity.yaml`.

### 4.5 Testing the engine itself

The backtester gets its own test suite before any strategy relies on it: known-answer tests (a hand-built 20-candle series where the correct trades are worked out by hand), fill-rule tests (SL/TP same bar, gaps through SL, limit not reached), a metrics test against a spreadsheet-computed result, golden-file tests that freeze each existing strategy's current numbers so the renovation can prove nothing changed, and a no-look-ahead test that shuffles future bars and asserts earlier signals don't change.

## 5. Data layer

### 5.1 Layout and schema

Data is split first by source, because MT5 and Delta symbols, sessions and contract specs differ, then by symbol, then one file per timeframe.

```text
data/
  mt5/XAUUSD/H1.csv
  mt5/EURUSD/M15.csv
  delta/BTCUSD/1h.csv
  delta/ETHUSD/15m.csv
```

Every file uses one schema regardless of source: `time_utc, open, high, low, close, volume, spread`. Time is always UTC ISO-8601 (MT5 server time is converted on ingest; this is the most common cause of parity failures). A canonical `Timeframe` enum maps `M15/H1` (MT5) and `15m/1h` (Delta) to the same internal values, so strategies never see broker-specific names.

### 5.2 Gatherers

`backend/data_feeds/mt5_feed.py` and `delta_feed.py` both implement the same `DataFeed` protocol: `history(symbol, tf, start, end)` and `stream(symbol, tf)` yielding closed candles. The trading worker and the `tlw data fetch` command use the same feeds, so live candles and backtest candles come from the same code path. MT5 data is fetched through the gateway (the boundary rule stays), and Delta data uses its public candles endpoint.

## 6. Backend design

### 6.1 Layers

Routes only parse the request and call a service. Services hold business logic and call repositories, brokers or the command queue. Brokers and data feeds sit behind protocols. This keeps each file small (the existing 200-line architecture rule stays enforced) and makes services testable without HTTP.

| Service | Responsibility |
| --- | --- |
| auth\_service | Dashboard login (JWT), password hashing, seed user from .env |
| watchlist\_service | Per-source watchlists; validates symbols against the active source's symbol list |
| market\_data\_service | Active data source (MT5 or Delta), candle reads, latest quotes |
| strategy\_service | List strategies from the registry, toggle per strategy and symbol, param overrides |
| trade\_service | Turns a signal or manual ticket into an `OrderIntent(entry, TP, SL, size)` and enqueues it; close/modify; positions and history |
| backtest\_service | Enqueue backtest jobs, list and read markdown reports |

### 6.2 Broker interface

```python
class Broker(Protocol):
    name: Literal["mt5", "delta", "paper"]
    def account(self) -> AccountInfo: ...
    def symbol_info(self, symbol: str) -> SymbolInfo: ...      # tick size, min lot, contract size
    def place(self, intent: OrderIntent) -> OrderResult: ...   # entry + SL + TP in one call where supported
    def modify(self, order_id: str, sl: float | None, tp: float | None) -> OrderResult: ...
    def close(self, position_id: str, qty: float | None = None) -> OrderResult: ...
    def positions(self) -> list[Position]: ...
```

The differences you mentioned ("sometimes trade code differs") stay inside the adapter. MT5 places a market or pending order with SL/TP attached and sizes in lots. Delta sizes in contracts and attaches TP/SL as bracket orders on the position, with product IDs instead of symbol names. `symbol_info()` hides those details so `trade_service` and `core/risk.py` can size orders the same way for both.

### 6.3 Configuration and secrets (.env)

```dotenv
# dashboard
APP_SECRET_KEY=
ADMIN_USERNAME=
ADMIN_PASSWORD=

# MT5 (used only by the gateway)
MT5_LOGIN=
MT5_PASSWORD=
MT5_SERVER=
MT5_GATEWAY_URL=http://mt5-gateway:8010
MT5_GATEWAY_TOKEN=

# Delta Exchange
DELTA_API_KEY=
DELTA_API_SECRET=
DELTA_BASE_URL=https://api.india.delta.exchange

# safety
LIVE_TRADING_ALLOWED=false     # hard ceiling; dashboard toggles cannot exceed it
MAX_RISK_PER_TRADE_PCT=0.5
MAX_DAILY_LOSS_PCT=2
```

Settings are loaded by pydantic-settings at startup and the process refuses to start if a required value for an enabled broker is missing. Secrets are never stored in the database or sent to the frontend; the dashboard only sees "MT5 connected as account ####1234". `.env.example` is committed and `.env` is gitignored and scanned by gitleaks in CI.

### 6.4 Trading flow

```text
Frontend toggle → API → command in Postgres → trading worker
   worker tick (on each closed candle per active symbol/timeframe):
     ActivationGate: LIVE_TRADING_ALLOWED && broker toggle && armed && strategy toggle && symbol enabled
     → strategy.decide(candles) → Signal
     → risk checks (size, daily loss, max positions, spread)
     → trade_service → broker.place(entry, SL, TP)
     → journal + reconcile → positions in DB → dashboard
```

The existing invariants are kept: the API never calls a broker, one worker owns an account via the lease, unknown broker outcomes are reconciled from the gateway journal instead of retried blindly, and a restart disarms everything.

## 7. Frontend dashboard

| Page | What it controls or shows |
| --- | --- |
| Overview | Account equity per broker, open P&L, today's trades, connection status for MT5 gateway and Delta |
| Trading control | MT5 trading on/off, Delta trading on/off, global Arm/Disarm, Emergency Stop (flatten all), live-allowed indicator from .env |
| Strategies | Card per strategy: status, version, latest backtest summary, toggle on/off, per-symbol toggles, param overrides with min/max from YAML |
| Watchlist | Data source switch (MT5 or Delta); symbol list and add/remove come from that source, so Delta shows crypto perpetuals and MT5 shows forex/metals/indices |
| Trades | Open positions (modify SL/TP, close), history with filters, CSV export, manual order ticket with entry/TP/SL |
| Backtests | Browse runs per strategy, render the markdown reports, start a new run |
| Settings | Risk limits (within .env ceilings), notifications, connection test buttons |

Toggle hierarchy shown clearly in the UI: a strategy only trades on a broker when the broker toggle is on, the system is armed, and the strategy plus symbol are enabled. Each disabled reason is shown next to the strategy so you can see why it is not trading.

## 8. Containers

| Service | Image | Notes |
| --- | --- | --- |
| postgres | postgres:16 | config, commands, trades, journal mirror |
| redis | redis:7 | worker wake-ups, live quote cache |
| migrate | backend | runs migrations then exits |
| api | backend | `uvicorn backend.api.main:create_app --factory` |
| trading-worker | backend | one replica per account (lease enforced) |
| research-worker | backend | backtest jobs from the dashboard; same engine as the CLI |
| frontend | frontend | Next.js |
| mt5-gateway | gateway | Windows host service, or Wine container profile `container-mt5` |

`data/` is mounted read-write for the workers and read-only for the API. `strategies/` is mounted read-only for runtime services and baked into the image for production. Compose profiles: `dev` (hot reload, paper broker default), `live` (real brokers), `container-mt5`. A `Makefile` wraps the common commands: `make up`, `make test`, `make backtest S=<id>`, `make fetch`.

MT5's Python package only runs on Windows, so the gateway stays a separate service; everything else runs on Linux containers and talks to it over HTTP with a token.

## 9. Live order testing with small accounts

Testing real orders during development is a good idea, but two practical points shape how:

**MT5 with 0 USD cannot open a position.** The broker rejects any order that needs margin, so you can only test the rejection path. For full MT5 testing (open, modify SL/TP, partial close, close), use an MT5 demo account from the same broker server. Demo accounts use the same order API and trade server rules, so the gateway code is exercised end to end. Keep the 0 USD live account for one final check that login, account identity verification and rejection handling work.

**Delta with about 52 INR** may be enough for the smallest contract on some perpetuals with leverage, but the minimum order size and initial margin per product need to be checked first; `delta/symbols.py` should read them from the products endpoint rather than hard-coding. If the margin is too low the order is rejected, which still validates signing, payload and error handling. If Delta offers a testnet for your account type, point `DELTA_BASE_URL` at it for repeated backend.tests.

The live smoke test suite (`backend/tests/live_smoke/`, never run in CI, only with `--live` and `LIVE_TRADING_ALLOWED=true`) does, per broker: verify account identity, fetch symbol info, place the minimum-size order with SL and TP far from market, confirm it appears in positions, modify SL/TP, close it, and confirm the journal and database agree. It refuses to run if the account balance is above a configured ceiling, so it can never accidentally fire on a funded account.

## 10. Migration plan from the current repo

Each phase leaves tests green and is shippable alone.

| Phase | Work | Proof it worked |
| --- | --- | --- |
| 0 | Freeze baseline: golden backtest numbers for every live strategy, route fixture, strategy hash fixture | Fixtures committed |
| 1 | Quick wins from the audit: delete retired frontend, `trade.py`, duplicate symbols router; fix stale docs | Frontend build + route tests pass |
| 2 | Build `backtester/` with its own test suite by extracting from `research/backtesting/` | Golden numbers reproduced exactly |
| 3 | Create `strategies/<id>/` folders; move signal code into `python/`, `.pine` and `.mq5` into their folders; write `strategy.yaml` from each `default.json`; fold `reports/startegy.json` values into `overrides` | Registry loads all; golden numbers unchanged |
| 4 | Registry-driven worker dispatch; delete `core/strategies/live.py` if/else and stub files | Paper trading run matches previous signals |
| 5 | Data: untrack `data/` and `reports/`, add `tlw data fetch`, unify CSV schema to UTC | Backtests reproduce from freshly fetched data |
| 6 | Backend: services layer, `/api` only, `brokers/` and `data_feeds/` folders, `.env` settings | Contract tests + API tests pass |
| 7 | Frontend: trading control, per-broker toggles, source-driven watchlist, backtest report browser | Manual walkthrough + typecheck/build |
| 8 | Live smoke tests on MT5 demo and Delta small account | Smoke suite green on both |
| 9 | Re-backtest everything with `tlw backtest --all` plus MT5 parity on each live strategy | All SUMMARY.md files show PASS or explained WARN |

Invariants that must hold throughout: only the gateway imports MetaTrader5; the API never calls a broker; restart disarms; unknown outcomes are reconciled, not retried; pyproject, Dockerfiles, compose mounts and `.dockerignore` change in the same commit as any folder move.

## 11. Definition of done

- Every strategy lives in exactly one folder with yaml, python, pine, mql5, changelog and backtests
- `tlw backtest --all` runs end to end and writes per-timeframe markdown reports with a parity section
- The backtester has its own passing test suite, including known-answer and no-look-ahead tests
- The live worker and the backtester import the same strategy file
- MT5 and Delta can each be toggled from the dashboard, and each strategy can be toggled per symbol
- Watchlist follows the selected data source
- Orders with entry, TP and SL have been placed, modified and closed on real connections (MT5 demo and Delta)
- `data/` and generated reports are out of git and reproducible from commands
- `check_architecture.py`, ruff, mypy, pytest and the frontend build are all green

## 12. Decisions to confirm

1. Which strategies are in v2 on day one (trendline, ensemble, pdhl, ma\_atr) and which move to `research/catalog/` as ideas only.
2. Whether the `strategies/research/` catalog of 14 ideas stays in git under `research/catalog/` or is archived elsewhere.
3. Whether you want an MT5 demo account for order testing (strongly recommended, since 0 USD cannot open positions).
4. Parity tolerances (defaults above) and whether a FAIL should block a strategy from being toggled live.
5. Whether the gateway runs on a Windows machine or in the Wine container for daily use.
