# Simple backtester

A small, deterministic backtest path that reuses the *live* strategy decision
code and keeps execution under review. It exists because the production
backtester is a portfolio engine with many moving parts: this path answers one
question at a time, and every number it prints can be traced to a file.

It is simulation only. It never imports a broker, never reads credentials, and
never places, modifies or closes an order.

## Run it

```bash
python -m backtester.simple \
  --strategy TrendlineBreakTrendVol \
  --symbol XAUUSD --timeframe 15min \
  --start 2022-05-04 --end 2026-12-01 \
  --split 2025-01-01
```

Defaults: `XAUUSD` / `15min`, risk-percent sizing at the bundle's own
`risk_percent`, `$10,000` start, output under `simple_backtests/`. Both fee
regimes always run; `--split` adds chronological train/test metrics.

Useful flags: `--tf`, `--from/--start`, `--to/--end`, `--initial-balance`,
`--sizing fixed|risk_percent`, `--lot`, `--risk-percent`, `--data-dir`,
`--output`, and `--parameters` (a JSON object or a path to one) to override the
bundle's hyperparameters explicitly.

## Method

1. **One decision code path.** `TrendlineDecider.at()` calls the same
   `TrendlineStrategy.decide_prepared()` the worker runs; `live()` calls
   `decide()` for the parity test. Execution rules live only in this module.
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
   `apps/worker/trading/manage.py` and only move in the favourable direction.
6. **No fitting.** No parameter search, no walk-forward optimisation, no
   re-simulation to "fix" a bad year. A split only slices metrics.

## Data selection

`load_series` prefers, in order:

1. `data/mt5/history_2016_2026/<SYMBOL>/<tf>.csv` (clean MT5 download),
2. `data/mt5/<SYMBOL>/<tf>.csv`,
3. `data/delta/<SYMBOL>/<tf>.csv`,
4. `data/<tf>_time/<SYMBOL>_<tf>.csv` and its `#` alias.

The chosen path, source label, row count, first/last timestamp and file SHA-256
are written into the report and manifest. Missing data raises instead of being
synthesised. `BTCEUR`-style or unverified symbols fail loudly because
`backtester/contract_specs.py` has the only accepted point/contract values.

## Fee regimes

Each run simulates the same strategy and data twice, using the validated
profiles in `backtester/costs.yaml` through `backtester/fee_regimes.py`:

| Profile | Spread | Slippage | Commission |
| --- | --- | --- | --- |
| `mt5` | 2 bps | 1 bp | $7 / lot |
| `delta` | 5 bps | 2 bps | $0 |

`delta` carries Delta's percentage taker fee as spread; the repository holds no
separate tax rate, so none is invented. Reports show one result section per
regime and the trades CSVs are per regime.

Sizing compounds on realised balance, so after the first trade the two regimes
can hold different lot sizes and diverge. The `mt5` profile's $7/lot commission
was calibrated on FX/metals lots: on BTCUSD, where one lot is one BTC, it is a
large fraction of a 1% risk unit. Treat the MT5 crypto block as a stress case,
not a broker quote.

## Output

```
simple_backtests/<Strategy>/<SYMBOL>_<tf>_<run_id>/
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
`simple_backtests/` is git-ignored because it is reproducible from a command.

Trades CSV columns: `trade_id, strategy_id, symbol, timeframe, regime, side,
entry_time, entry_price, entry_fill_price, exit_time, exit_price,
exit_fill_price, quantity, gross_pnl, spread_cost, slippage_cost, commission,
funding, costs, net_pnl, exit_reason, bars_held`.

## Adding a strategy

Create an adapter in `backtester/simple/strategies.py` that:

- subclasses nothing, exposes `strategy_id`, and wraps the bundle's live class;
- implements `prepare(frame)` once per run and `at(prepared, i)` per bar by
  delegating to the bundle's pure per-bar function;
- returns `backtester.simple.decision.Decision` (never a broker call, never an
  order), with positive `sl_distance`/`tp_distance` on entries.

Then extend `build_decider`. Nothing else in the engine changes.

## Known limits

- One position per symbol, no partial closes, no equity circuit breaker, no
  max-spread gate, no multi-symbol portfolio.
- Entries are only queued while flat. The live worker's `execute()` currently
  closes and reverses on an opposite signal; that divergence is a pre-existing
  finding and is documented rather than silently modelled.
- Stop placement uses the adapter's ATR distances; other `sl_mode` variants are
  not expressible through `decide_prepared`.
- Funding is zero because both profiles carry a zero daily rate.
- Delta tax on fees is not modelled; only the taker fee above.
- Results are for one broker feed and are not a profitability claim.
