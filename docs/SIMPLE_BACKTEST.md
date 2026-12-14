# Simple backtester

A small, deterministic backtest path that reuses the *live* strategy decision
code and keeps execution under review. It exists because the production
backtester is a portfolio engine with many moving parts: this path answers one
question at a time, and every number it prints can be traced to a file.

It is simulation only. It never imports a broker, never reads credentials, and
never places, modifies or closes an order.

## Run it

Every registered bundle has its own runnable entry point. It accepts a CSV, a
date range, and that bundle's own hyperparameters:

```bash
python -m strategies.TrendlineBreakTrendVol.python.backtest \
  --csv data/mt5/history_2016_2026/XAUUSD/15min.csv \
  --symbol XAUUSD --timeframe 15min \
  --from 2022-05-04 --to 2026-12-01 \
  --split 2025-01-01
```

| Bundle | Entry point | Defaults |
| --- | --- | --- |
| TrendlineBreakTrendVol | `strategies.TrendlineBreakTrendVol.python.backtest` | XAUUSD 15min |
| EnsembleBestStrategy | `strategies.EnsembleBestStrategy.python.backtest` | USDJPY 15min |
| MomentumBreakoutV1 | `strategies.MomentumBreakoutV1.python.backtest` | EURUSD 15min |
| OptimizedUSDBest | `strategies.OptimizedUSDBest.python.backtest` | USDJPY 15min |
| ScalpingProV2 | `strategies.ScalpingProV2.python.backtest` | EURUSD 15min |
| TrendFollowerDCA | `strategies.TrendFollowerDCA.python.backtest` | BTCUSD 1hr |
| Luxalgo | `python -m backtester.simple --strategy Luxalgo` or `tlw backtest Luxalgo` | XAUTUSD/PAXGUSD 5min/15min |

`python -m backtester.simple --strategy <Name>` is the same path with an
explicit strategy. Without `--csv` the clean in-repo series is selected.

Hyperparameters are read from the bundle's `strategy.yaml` and `default.json`
for the chosen symbol, in the same order the worker applies them. They are not
copied into the runner. `--list-params` prints exactly what a run would use, and
`--parameters` (a JSON object or a path to one) overrides individual keys
explicitly.

Defaults: risk-percent sizing at the bundle's own `risk_percent`, `$10,000`
start, output under `strategies/<Strategy>/trades/`. Both fee regimes always run; `--split`
adds chronological train/test metrics.

Useful flags: `--csv`, `--tf`, `--from/--start`, `--to/--end`,
`--initial-balance`, `--sizing fixed|risk_percent`, `--lot`, `--risk-percent`,
`--max-loss-per-trade`, `--broker mt5|delta|both`, `--data-dir`, `--output`,
`--parameters`, and `--list-params`.

Luxalgo intentionally has one Python source file, `strategies/Luxalgo/python/luxalgo.py`.
Its Pine-derived signals are prepared by the shared simple engine; no second
`python/backtest.py` wrapper is created. A single Delta or MT5 run writes the
canonical CSV to `strategies/Luxalgo/trades/luxalgo_<symbol>_<timeframe>.csv`.

For a reproducible Delta run, select `--broker delta`. The runner then prefers
`data/delta/<SYMBOL>/<timeframe>.csv`, uses the verified Delta contract (whole
contract quantities, product leverage, maker/taker fees and 18% GST), and writes
only the Delta result block. `--max-loss-per-trade 5` is a ceiling: if the
strategy's requested risk is $3, the position remains a $3-risk position. A
market gap can exceed the modeled stop risk because the simulator fills a
gapped stop at the bar open.

Small accounts are explicit. This runs a bundle at the contract's minimum lot on
a `$100` balance:

```bash
python -m strategies.MomentumBreakoutV1.python.backtest \
  --csv data/mt5/history_2016_2026/EURUSD/15min.csv \
  --symbol EURUSD --timeframe 15min \
  --from 2022-09-19 --to 2026-12-01 \
  --initial-balance 100 --sizing fixed --lot 0.01 \
  --output strategies/MomentumBreakoutV1/trades/MIN_QTY_100USD
```

`0.01` is the smallest size every supported contract accepts (`lot_min`), and
the balance and sizing are recorded in `run_manifest.json`, so a run cannot be
mistaken for another configuration. A minimum lot is not small risk: one 0.01
XAUUSD lot is about one ounce, so a 1% gold move is roughly 1% of a `$10,000`
account but over 30% of a `$100` one.

## Method

1. **One decision code path.** `TrendlineDecider.at()` calls the same
   `TrendlineStrategy.decide_prepared()` the worker runs; `live()` calls
   `decide()` for the parity test. The ensemble bundles are driven through the
   same `prepare`/`signal`/`decide` surface their live runtime exposes, so the
   preset names share one implementation instead of five drifting copies.
   Execution rules live only in this module.
2. **Closed bars only.** A decision at bar `i` uses no row after `i`. The
   truncation-invariance test re-prepares `frame[:i+1]` and requires the same
   decision.
3. **Next-open fills.** An order queued at bar `i` fills at `open[i+1]`. The
   last bar cannot fill; an open trade is closed there at that bar's close.
4. **Real costs on both sides.** Entry and exit cross the profile's half-spread
   plus slippage; commission is per lot; funding accrues on completed 24h
   periods. The trade record reports the raw price move and each cost so
   `net_pnl = gross_pnl - costs` can be checked by hand.
5. **Honest exits.** Stops and targets sit at the strategy's own ATR distances.
   They are checked intrabar from the entry bar onwards, with a stop assumed
   first when one bar touches both. Breakeven/trailing mirror
   `backend/worker/trading/manage.py` and only move in the favourable direction.
6. **No fitting.** No parameter search, no walk-forward optimisation, no
   re-simulation to "fix" a bad year. A split only slices metrics.
7. **Account currency.** Profit, spread and margin are booked in the contract's
   quote currency. JPY-quoted pairs are converted to USD at the trade price, as
   the paper broker does; commission and funding are already USD. Without this a
   one-yen USDJPY move would be booked as one dollar.

## Data selection

An explicit `--csv` wins. Otherwise `load_series` prefers, in order:

1. `data/mt5/history_2016_2026/<SYMBOL>/<tf>.csv` (clean MT5 download),
2. `data/mt5/<SYMBOL>/<tf>.csv`,
3. `data/delta/<SYMBOL>/<tf>.csv`,
4. `data/<tf>_time/<SYMBOL>_<tf>.csv` and its `#` alias.

An explicit CSV is recorded with `source: "csv"` so it is never confused with
the in-repo series. The chosen path, source label, row count, first/last
timestamp and file SHA-256 are written into the report and manifest. Missing
data raises instead of being synthesised.

Contract metadata comes from
`backtester/contract_specs.py` (the research-verified XAUUSD and crypto
contracts). FX pairs use the repository's existing `backtester/specs.py`
conventions (100,000-unit lots, 1% margin) and the paper broker's digit
convention. The verified registry is not widened for them, because its
membership also gates the trendline and PDHL research jobs.

## Fee regimes

Each run simulates the same strategy and data twice, using the validated
profiles in `backtester/costs.yaml` through `backtester/fee_regimes.py`:

| Profile | Spread | Slippage | Commission / exchange fees |
| --- | --- | --- | --- |
| `mt5` | 2 bps | 1 bp | $7 / lot |
| `delta` | 5 bps | 2 bps | maker/taker percentage + 18% GST |

`delta` applies percentage maker/taker fees to order notional and 18% GST to
those fees. Verified product metadata overrides the BTCUSD/ETHUSD default rates
when available. Reports show one result section per regime and the trades CSVs
are per regime.

Sizing compounds on realised balance, so after the first trade the two regimes
can hold different lot sizes and diverge. The `mt5` profile's $7/lot commission
was calibrated on FX/metals lots: on BTCUSD, where one lot is one BTC, it is a
large fraction of a 1% risk unit. Treat the MT5 crypto block as a stress case,
not a broker quote.

## Output

```
strategies/<Strategy>/trades/<SYMBOL>_<tf>_<run_id>/
├── report.md
├── metrics.json
├── run_manifest.json
├── trades_<SYMBOL>_<tf>_mt5.csv
├── trades_<SYMBOL>_<tf>_delta.csv
├── equity_curve_mt5.csv
└── equity_curve_delta.csv
```

`run_id` is a hash of the data file, effective parameters, sizing and source
code — not a timestamp. Re-running the same inputs produces the same directory
name and byte-identical `report.md`, `metrics.json` and trades CSVs.
Generated `trades/` directories are git-ignored because they are reproducible
from a command, while the strategy source remains in one bundle.

Trades CSV columns: `trade_id, strategy_id, symbol, timeframe, regime, side,
entry_time, entry_price, entry_fill_price, exit_time, exit_price,
exit_fill_price, quantity, gross_pnl, spread_cost, slippage_cost, commission,
funding, costs, net_pnl, exit_reason, bars_held, points`.

`points` is the signed executed price movement in the contract's points
(`(exit_fill_price - entry_fill_price) / contract.point`, signed by side). It
reflects spread and slippage in the actual execution while remaining independent
of lot size and cash fees. It is not per-regime constant: spread and slippage
move the fills, a stop on a different bar ends the trade at a different price,
and the two regimes can therefore hold different trades. Compare the same
strategy across regimes by trade count and by costs, not by assuming identical
point totals.

Runs written before this column existed are still read: the dashboard derives
execution points from fill columns and the contract's point size; artifacts
without fill columns use the raw-price fallback.

## Dashboard

The dashboard reads these directories directly; there is no publish or copy
step. On the **Strategies** page header, click **Stored backtests →**. Each run
appears there once per fee regime; open one to inspect its summary, equity
curve, month-wise heatmap, year-wise and day-of-week breakdowns, every trade and
the Markdown report. The heatmap can switch between net P&L and captured
points; the year and weekday cards show both. Negative points stay negative
everywhere (summary KPI, cards, trades table): values are never clamped to zero,
and each side of the heatmap is scaled independently so losing months remain
visible.

The API reuses the existing backtest routes:

| Endpoint | Simple-run behaviour |
| --- | --- |
| `GET /api/research/backtests` | lists both regimes with `engine: "simple"` |
| `GET /api/research/backtests/{id}` | summary, trades and a downsampled equity curve |
| `GET /api/research/backtests/{id}/files/{name}` | `trades.csv`, `equity.csv`, `report.md`, `manifest.json`, `metrics.json` |

`STRATEGIES_DIR` selects the canonical strategy root (default `strategies`).
Compose mounts it read-only into the API and read-write into the research
worker. Because generated `trades/` directories are git-ignored, the dashboard
shows runs generated on this machine, not a shared archive. The old
`SIMPLE_BACKTEST_DIR` environment variable remains a compatibility override for
existing test harnesses.

## Adding a strategy

A registered bundle is picked up automatically: `build_decider` resolves it
through `strategies.registry`, and `EnsembleDecider` drives any runtime that
exposes `prepare`/`signal`/`decide`. To add one:

1. add the bundle under `strategies/<Name>/` with `strategy.yaml`,
   `default.json`, and its canonical `python/` implementation;
2. add `strategies/<Name>/python/backtest.py` that calls
   `backtester.simple.strategy_cli.main` with the bundle id and defaults
   (copy an existing one of the six);
3. only if the bundle exposes a different decision surface, add a dedicated
   adapter in `backtester/simple/strategies.py` that returns
   `backtester.simple.decision.Decision` with positive `sl_distance` and
   `tp_distance` on entries.

Nothing in the engine changes, and the live and backtest decisions remain one
code path.

## Known limits

- One position per symbol, no partial closes, no equity circuit breaker, no
  max-spread gate, no multi-symbol portfolio.
- Entries are only queued while flat. The live worker's `execute()` currently
  closes and reverses on an opposite signal; that divergence is a pre-existing
  finding and is documented rather than silently modelled.
- Stop placement uses the adapter's ATR distances; other `sl_mode` variants are
  not expressible through `decide_prepared`.
- Funding is zero because both profiles carry a zero daily rate.
- Delta GST is modelled at 18% of the applicable trading fee. Funding and
  settlement charges remain explicit profile inputs and default to zero until
  historical product-specific data is supplied.
- Results are for one broker feed and are not a profitability claim.
