# Historical backtesting workflow

Deterministic, simulation-only backtests for the ensemble strategy used by the trading
worker. The workflow reads local historical candles, runs the same signal logic and
ATR-based stop/target rules, and writes JSON/CSV reports. It never creates a broker
connection, never imports the MT5 gateway, and does not read or change
`ALLOW_LIVE_TRADING`.

## Quick start

Run a backtest directly from the repository root:

```bash
python -m research.backtesting.workflow.cli \
  --symbol BTCUSD --timeframe 1hr \
  --start 2025-06-01 --end 2025-09-01 \
  --initial-balance 10000 --sizing fixed --lot 0.01 \
  --spread-bps 3 --slippage-bps 1 --output reports
```

Or use the checked-in example configuration:

```bash
python -m research.backtesting.workflow.cli \
  --config research/backtesting/workflow/config.example.json
```

`--no-write` runs the simulation and prints metrics without writing files. `--name`
sets the report file stem. Without `--name`, the stem is derived from the symbol,
timeframe, and date range.

The same workflow is available as the `strategy_backtest` research job:

```bash
curl -X POST http://localhost:8000/research/jobs \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "strategy_backtest",
    "symbol": "BTCUSD",
    "timeframe": "1hr",
    "start": "2025-06-01",
    "end": "2025-09-01",
    "initial_balance": 10000,
    "sizing_mode": "fixed",
    "lot": 0.01,
    "spread_bps": 3,
    "slippage_bps": 1,
    "sl_atr": 1.5,
    "tp_atr": 2.0,
    "seed": 42
  }'
```

The research worker writes `<REPORTS_DIR>/<job id>.json` plus `_equity.csv`,
`_drawdown.csv`, and `_trades.csv` companions. `REPORTS_DIR` defaults to `reports/`.

## Configuration

All fields are validated before a run starts. Unknown fields, retired `*m` symbols,
and unsupported timeframes are rejected instead of ignored.

| Field | Default | Meaning |
| --- | --- | --- |
| `symbol` | required | `BTCUSD`, `ETHUSD`, or `XAUUSD` |
| `timeframe` | required | One of the platform timeframes: `1min`, `5min`, `15min`, `30min`, `1hr`, `4hr`, `1day` |
| `start`, `end` | full file | Inclusive UTC bounds |
| `initial_balance` | `10000` | Starting account balance |
| `strategy` | `EnsembleBestStrategy` | Preset supplying symbol hyperparameters; `null` for explicit parameters only |
| `parameters` | `{}` | Strategy parameter overrides applied after the preset |
| `sizing.mode` | `fixed` | `fixed` or `risk_percent` |
| `sizing.lot` | `0.01` | Fixed volume in lots |
| `sizing.risk_percent` | `1.0` | Equity percentage risked when the stop is hit |
| `costs.spread` | `null` | Absolute spread in price units; overrides `spread_bps` |
| `costs.spread_bps` | `null` | Spread in basis points; `null` uses the symbol default |
| `costs.slippage_bps` | `1.0` | Adverse slippage on every fill |
| `costs.commission_per_lot` | `null` | Round-turn commission per lot, split across entry and exit |
| `costs.delay_bars` | `1` | Bars between a closed signal bar and the fill; minimum `1` |
| `risk.sl_atr` | `1.5` | Stop distance in ATR multiples |
| `risk.tp_atr` | `2.0` | Target distance in ATR multiples |
| `max_positions` | `5` | Portfolio position limit |
| `max_positions_per_symbol` | `1` | Per-symbol position limit |
| `max_margin_usage` | `1.0` | Fraction of equity usable as margin |
| `seed` | `42` | Recorded in the report; the simulation has no random draws |
| `output_dir` | `reports` | Report directory |

`spec_overrides` may override simulation-only contract values (`contract_size`,
`margin_rate`, `lot_step`, `lot_min`, `lot_max`, `spread_bps`,
`commission_per_lot`). These values never reach a broker.

## Historical data

Candles are read from `DATA_DIR` (default `data/`) using the existing layout:

```text
data/<timeframe>_time/<resolved symbol>_<timeframe>.csv
```

Required columns are `ts` (or `time`), `open`, `high`, `low`, `close`, and `volume`.
Rows are parsed as UTC, sorted by timestamp with a stable sort, and de-duplicated.
Rows with non-numeric values, non-positive prices, negative volume, or inconsistent
high/low ranges are dropped and counted in `data.dropped_rows`.

Symbol resolution:

| Requested | Data file candidate |
| --- | --- |
| `BTCUSD` | `BTCUSD#`, then `BTCUSD` |
| `ETHUSD` | `ETHUSD#`, then `ETHUSD` |
| `XAUUSD` | `XAUUSD#`, then `XAUUSD` |

Retired `BTCUSDm`, `ETHUSDm`, and `XAUUSDm` names are rejected. Current repository
data covers `BTCUSD#` and `ETHUSD#` (plus FX pairs, which this workflow rejects).
There is no `XAUUSD` series under `data/`; a run fails with a clear
`DataUnavailable` message listing what is available. Add
`data/<timeframe>_time/XAUUSD_<timeframe>.csv` to enable it.

## Execution model

1. Indicators and the ensemble signal are computed from the closed bar only. Signals
   never use the current or future bar's high/low/close for entry decisions.
2. A `BUY`/`SELL` signal schedules a market fill `costs.delay_bars` bars later, at that
   bar's open (the default is the next bar).
3. Entry and exit fills include the half-spread and adverse slippage. Commission is
   charged on entry and exit.
4. The stop and target are set from the signal bar's ATR and the actual fill price, so
   the risk distance matches the live `sl_atr`/`tp_atr` rules.
5. If a stop and target are both touched inside one bar, the stop is assumed first.
   Gapped stops fill at the bar open, never at a better price.
6. An opposite signal closes the existing position at the fill bar open before the
   new position is considered.
7. Duplicate order identifiers are rejected, so a signal cannot execute twice.
8. Open positions are marked to market at each candle close. Equity, exposure, and
   margin usage are recorded per bar.

Orders are checked against lot step/limits, per-symbol and portfolio position limits,
and available margin. Rejections are logged with a reason and counted in the report.

## Metrics and reports

The JSON report contains:

- `metrics`: initial/final balance, net profit, total return percent, gross profit and
  loss, trade counts, win rate, profit factor, expectancy, average/best/worst trade,
  max drawdown percent, Sharpe (only when at least 30 returns have non-zero variance),
  average/max exposure and margin usage, total commission/spread/slippage cost,
  rejection count, and exit-reason counts.
- `daily_returns` and `monthly_returns`: period-end equity changes.
- `equity_curve`: per-bar balance, equity, open positions, exposure, and margin usage.
- `drawdown_curve`: drawdown percent from the running equity peak.
- `trades`: entry/exit prices and times, volume, stop/target, gross and net PnL, cost
  breakdown, exit reason (`SL`, `TP`, `REVERSAL`, or `END`), and strategy name.
- `rejections`: request identifier and reason for every refused order.
- `data`, `parameters`, `signal_counts`, `assumptions`, and the resolved `config`.

CSV companions are written for the equity curve, drawdown curve, and trade log.
Reports are written atomically.

Metrics are computed from simulated fills only. They are not a forecast and do not
claim that the strategy is profitable.

## Tests

```bash
python -m pytest \
  tests/unit/test_backtest_data.py \
  tests/unit/test_backtest_signals.py \
  tests/unit/test_backtest_execution.py \
  tests/unit/test_backtest_engine.py \
  tests/unit/test_backtest_metrics.py \
  tests/integration/test_research.py -q
```

Coverage includes symbol/timeframe resolution, empty and partial datasets, UTC
ordering, signal causality (future bars cannot change past signals), stop/target
execution, gap behavior, spread/slippage/commission, risk-based sizing, duplicate
order prevention, deterministic repeated runs and byte-identical reports, and a
paper-broker parity check for the same quote path.

## Assumptions and limitations

- Candles are the only market data. Intrabar order is unknown; the stop-first rule is
  conservative. Slippage is a fixed adverse basis-point amount, not a depth model.
- A run covers one symbol and mirrors the live worker's one-position-per-symbol
  behavior. The account simulator enforces configurable position limits and can be
  extended to multi-symbol portfolios, but the engine does not schedule them yet.
- Spread and commission are assumptions supplied by configuration or symbol defaults;
  they are not broker-specific quotes.
- Annualization uses a crypto calendar (365.25 days) for `BTC`/`ETH` symbols and an FX
  calendar (252 days) otherwise. Sharpe is reported only when statistically
  meaningful; otherwise `sharpe` is `null` with an explanatory `sharpe_note`. The
  Sharpe calculation includes the flat indicator-warmup bars, which slightly lowers
  the measured return volatility.
- Data quality is limited to what the CSV contains. Missing bars are not synthesized.
- This workflow is research-only. It does not start workers, containers, or live
  execution, and it cannot place orders.
