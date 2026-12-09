# Trendline Break EA backtest (XAUUSD M15)

Simulation-only port and backtest of the `TrendlineBreakEA.mq5` logic, which is
itself a port of **"Trendlines with Breaks [LuxAlgo]"**.

> Attribution: original Pine indicator (c) LuxAlgo, CC BY-NC-SA 4.0.
> This derivative keeps the attribution, is non-commercial, and is shared under
> the same licence.

No broker adapter, MT5 gateway, live order path, or `ALLOW_LIVE_TRADING` flag is
imported or changed. The simulator only reads CSV history.

The EA inputs are preserved as `--preset ea_default`. Two measured adaptations
live in `research/backtesting/trendline/presets.py`; they and the evidence behind
them are in [Adaptation](#adaptation-what-actually-moves-the-needle).

## What was ported

| EA block | Backtest implementation |
| --- | --- |
| Pivot high/low confirmed after `InpLength` bars | `indicators.pivot_flags` |
| ATR / stdev / linreg slope, line decay | `indicators.slope_series`, `trendline_state` |
| Breakout transition `0 -> 1` only | `trendline_state` (one signal per pivot) |
| `InpReplayBars` state rebuild | rolling pivot window in `trendline_state` |
| ADX / EMA / ADX+EMA / HTF EMA filter | `signals.prepare`, `filters.htf_trend` |
| Entry on next bar open | `simulate.run` schedules a pending order at bar close |
| SL: ATR / swing / candle, min stop distance | `stops.entry_stop` |
| TP = RR x risk (default 2.5) | `execution.open_position` |
| Breakeven and ATR trailing | `stops.update_trailing` |
| Risk % or fixed-lot sizing | `sizing.size_position` |
| One position at a time (`close_on_opposite=false`) | `simulate.run` |

## Data

Two XAUUSD M15 files sit side by side. The loader prefers the MT5 file when a
run asks for `XAUUSD`; the EV file stays for reproducing the earlier numbers.

| File | Source | Range | Bars | Median spread |
| --- | --- | --- | ---: | ---: |
| `data/15min_time/XAUUSD_15min.csv` | MT5 terminal bridge (Elefin-Demo) | 2022-04-27 → 2026-12-07 | 100,000 | $0.10 |
| `data/15min_time/XAUUSD#_15min.csv` | EV Trading Labs public feed | 2023-01-02 → 2025-12-31 | 70,915 | $0.39 |

Both use `ts,open,high,low,close,volume,ask_open,ask_high,ask_low,ask_close`.

### MT5 (primary)

```bash
python -m research.backtesting.trendline.fetch_mt5 \
  --out data/15min_time/XAUUSD_15min.csv
```

- Read-only pull over the same RPyC bridge the trading gateway uses. Only
  `copy_rates_from_pos` is called; no order function is reachable from here.
- MT5 quotes **bid** bars plus a per-bar `spread` in points, so ask OHLC is
  `bid + spread * point`. Spread: median $0.10, p99 $0.30, max $4.80, 234 bars
  at zero.
- Bars arrive in the broker's server clock. The offset is measured from the live
  tick (2 h on this account) and subtracted, so the CSV is UTC. The offset is
  constant year-round: the same bars line up with the UTC-labelled EV feed at a
  fixed +5 h shift in **both** January and July.
- Cross-check against the EV feed on 2023-2025: 99-100% of overlapping bars
  match within $0.50, median difference $0.08-0.14. Same market, different
  clock labels and spreads.
- The final bar is the one still forming at pull time; the simulator closes any
  open position on it.

### EV Trading Labs (2023-2025 archive)

- **Source:** EV Trading Labs public simulator dataset (`XAUUSD/M15`).
- **Provenance:** `python -m research.backtesting.trendline.fetch_data --years 2023 2024 2025`.
  The free endpoint returns HTTP 401 for 2026, which is why that file stops at
  2025-12-31 and why the MT5 feed is used for anything later.
- Spreads are much wider than the MT5 feed ($0.39 median), so the same strategy
  trades slightly worse on this file. Do not mix sources inside one run.

## Execution assumptions

- Signals are calculated only from **closed bars**; entry is filled at the
  **open of the next bar**.
- BUY enters at the ask open, exits at the bid; SELL enters at the bid open,
  exits at the ask. The source spread is therefore paid on every trade.
- Adverse slippage defaults to 2 points = **$0.02 per ounce** on entry and exit.
  Commission defaults to **$0 per lot round turn**.
- Contract: 100 oz per lot, point 0.01, lot step 0.01, leverage 100.
- Risk sizing uses 1% of current balance and the initial stop distance.
- Initial stops use closed-bar ATR/swing/candle values, matching the EA.
- When the bar range touches both SL and TP, **SL is assumed first**.
- Gaps through a stop fill at the bar open; favourable gaps through TP fill at
  the open.
- Breakeven/trailing are evaluated at bar close, not tick by tick. This is more
  conservative than the EA's `OnTick` management but not identical.
- An open position is marked to market on every M15 close; a final position is
  closed at the last bar so the result is complete.

## Configuration

Defaults mirror the EA inputs: `length=14`, ATR slope `1.0`, `sl_mode=atr`,
`sl_atr_mult=1.5`, `rr=2.5`, ADX+EMA filter (`ADX >= 22`, +DI/-DI agreement,
EMA 50 slope over 5 bars), breakeven at `1R`, trailing from `1.5R` at `1.5 x ATR`.
See `research/backtesting/trendline/params.py` for every field.

`--preset` selects one of the named sets in
`research/backtesting/trendline/presets.py`; individual flags still override it.

| Preset | What it changes | Purpose |
| --- | --- | --- |
| `ea_default` | nothing | faithful port, use this to audit the EA |
| `trend_vol` | `trend_filter=htf_ema`, `rr=4.0`, `min_atr_pct=0.12` | measured adaptation, see below |
| `swing` | `trend_filter=htf_ema`, `sl_mode=swing` | low-frequency structural-stop variant |

### The EA now ships `trend_vol`

`mql5_scripts/Luxalgo.mql5` (version 1.10) defaults to `InpTrendFilter=TF_HTF_EMA`,
`InpRR=4.0` and `InpMinAtrPct=0.12`. That is behaviourally the same as
`--preset trend_vol`:

- H4 EMA50 with a 5-bar slope check, read from the last *closed* HTF bar.
- `ATR(14) / close * 100 >= 0.12`, evaluated on the signal bar.
- An unreadable ATR blocks the entry, matching the backtest's non-finite-ATR
  handling.
- `OnInit` rejects an HTF timeframe that is not actually above the chart.

To recover the original 1.00 behaviour: `TF_ADX_EMA`, `InpRR=2.5`,
`InpMinAtrPct=0`. Only the entry/exit defaults changed; the signal state
machine, sizing, and trade handling are untouched.

## Run

```bash
# Full sample on the MT5 feed, up to the latest closed bar
python -m research.backtesting.trendline.cli \
  --symbol XAUUSD --timeframe 15min \
  --start 2023-01-01 --end 2026-12-08 \
  --out reports/trendline_xauusd_m15_mt5

# 2026 in isolation, starting from a fresh 10,000 balance
python -m research.backtesting.trendline.cli \
  --symbol XAUUSD --timeframe 15min \
  --start 2026-01-01 --end 2026-12-08 \
  --out reports/trendline_xauusd_2026_ytd

# Adaptation preset (writes to reports/trendline_xauusd_m15_trend_vol/)
python -m research.backtesting.trendline.cli --preset trend_vol \
  --symbol XAUUSD --start 2023-01-01 --end 2026-12-08
```

Add `--no-write` for console output only or `--json` for the full summary.
Useful overrides: `--rr`, `--risk-percent`, `--fixed-lot`, `--no-use-risk`,
`--sl-mode`, `--trend-filter`, `--adx-min`, `--initial-balance`,
`--slippage-points`, `--commission-per-lot`, `--max-spread-points`,
`--min-atr-pct`, `--confirm-atr`, `--max-risk-atr`, `--breakeven-r`,
`--trail-start-r`, `--trail-atr-mult`, `--no-use-trailing`,
`--allow-buy/--no-allow-buy`.

## Outputs

`reports/trendline_xauusd_m15_mt5/` (EA defaults),
`reports/trendline_xauusd_m15_trend_vol/`, `reports/trendline_xauusd_2026_ytd/`
and `reports/trendline_xauusd_2026_ytd_trend_vol/`:

| File | Contents |
| --- | --- |
| `summary.json` | All metrics, assumptions, monthly table, streaks |
| `monthly.csv` | Month, balances, realized PnL, return %, trades, win rate, PF |
| `trades.csv` | Every simulated trade with entry/exit, R, costs, balance |
| `equity.csv` | Per-bar balance, mark-to-market equity, in-position flag |
| `drawdown.csv` | Per-bar drawdown in currency and percent |

Definitions:

- **Monthly return** is realized PnL for trades that *exited* in that month,
  divided by the balance at the start of the month.
- **Max drawdown** uses the per-bar mark-to-market equity curve, not only closed
  trades.
- **Max losing streak** is the longest run of consecutive negative net trades.

## Stored runs and the dashboard

The same engine is exposed through the dashboard so a run can be launched and
inspected without the CLI. `research/backtesting/trendline/job.py` runs one
simulation and writes a self-contained folder:

```text
reports/trendline/<run_id>/
  manifest.json    id, strategy, symbol, timeframe, preset, created_at, metrics, costs
  summary.json     full stats, monthly table, streaks
  detail.json      summary + down-sampled equity + yearly/daily buckets + extremes + all trades
  trades.csv       every trade
  equity.csv       per-bar balance/equity/drawdown
  job.json         the submitted payload and every resolved parameter
  reproduce.sh     exact CLI command that regenerates the run
```

Flow:

1. `POST /api/research/jobs` with `kind=trendline`, `symbol`, `timeframe`,
   `preset`, `start`, `end`, `initial_balance` queues a worker command.
2. `apps/worker/research/jobs.py` dispatches it to
   `research.backtesting.trendline.job.run_job`, which reads the local CSV and
   writes the folder above.
3. `GET /api/research/backtests` lists stored manifests (newest first),
   `GET /api/research/backtests/{id}` returns the detail payload, and
   `GET /api/research/backtests/{id}/files/{name}` serves whitelisted artefacts.
4. `/dashboard/backtests` shows the run dropdown, the launch form, the equity
   + drawdown chart, the whole-result metrics, year/month/day tables, every
   trade (200 at a time, "Show all" to expand), the extremes, and the
   reproducible files. `/dashboard/backtests?run=<id>` opens one run
   directly, and the dashboard home carries a compact dropdown of recent runs
   that links to the same page.

The same stored-run format is shared with the **BoomingBulls PDHL** engine
(`reports/pdhl/`, see `docs/BOOMINGBULLS_PDHL.md`): the API lists both roots and
the dashboard shows either strategy in the same dropdown, because the run id is
unique across engines. `trendline` runs keep their own root and reproduce
script; nothing about an existing trendline run changes.

Symbols are gated on `research/backtesting/contract_specs.py`. Only XAUUSD,
BTCUSD and ETHUSD have a verified contract size/point/leverage there; the API
rejects anything else rather than guessing a contract size and silently
producing wrong PnL. BTCUSD and ETHUSD feeds are bid-only, so their ask is
rebuilt from the documented fractional spread and the manifest records that.

`reports/trendline/` is run output, not source: each run is self-contained
(including `job.json` and `reproduce.sh`), so deleting a folder only loses that
run's stored numbers, never the code needed to regenerate them.

Nothing in this path touches the broker, the MT5 gateway or
`ALLOW_LIVE_TRADING`; it is simulation over local CSVs only.

## Results through 2026-12-07 (defaults, MT5 feed)

```text
XAUUSD 15min 2023-01-03 02:00 -> 2026-12-07 18:15
rows=85321 trades=729
net=-1762.25 return=-17.62% max_dd=-39.89%
win_rate=31.0% pf=0.95 max_losing_streak=22
```

| Metric | Value |
| --- | ---: |
| Final balance | $8,237.75 |
| Gross profit / loss | $31,267.24 / -$33,029.49 |
| Expectancy | -$2.42 / trade |
| Average win / loss | +$138.35 / -$65.66 |
| Best / worst trade | +$282.26 / -$325.62 |
| Total R | -10.11R |
| Max drawdown | -$4,285.34 / -39.89% |
| Drawdown window | 2023-03-30 -> 2024-09-05 |
| Max losing / winning streak | 22 / 5 |
| Sharpe (daily, annualised) | -0.176 |
| Exposure | 8.54% of bars |
| Positive months | 22 / 48 |

Year by year: 2023 -$2,400.73, 2024 -$799.41, 2025 +$629.87, **2026 +$808.02**.
Longs made +$1,343.97 over 346 trades; shorts lost -$3,106.22 over 383. Exits:
583 stops, 146 targets.

### 2026 in isolation

`reports/trendline_xauusd_2026_ytd/` starts from a fresh $10,000 on 2026-01-01:

| Metric | Value |
| --- | ---: |
| Net / return | +$1,137.24 / **+11.37%** |
| Profit factor | 1.111 |
| Trades | 182 (63 W / 119 L, 34.6%) |
| Expectancy | +$6.25 |
| Max drawdown | -$1,520.07 / -14.34% |
| Max losing streak | 15 (-$1,170.53, 2026-04-02 -> 2026-04-29) |
| Sharpe | 0.66 |
| Positive months | 6 / 12 |

Best month +12.05% (Jun), worst -6.95% (Apr). Longs +$1,285.78, shorts -$148.54.

### Same window on the EV feed (2023-2025 only)

| Feed | Net | Return | PF | Trades | Win rate | Max DD | Streak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MT5 (median $0.10 spread) | -$2,570.27 | -25.70% | 0.90 | 547 | 29.8% | -39.89% | 22 |
| EV (median $0.39 spread) | -$3,700.71 | -37.01% | 0.85 | 577 | 28.2% | -57.31% | 19 |

The spread difference alone moves the 2023-2025 result by about 11 points and
also changes trade count, because the EA's minimum stop distance is
`max(min_stop_points, spread)`.

The monthly table and full trade list are in the report directories. These are
workflow results, **not a profitability claim**. At 1:2.5 the break-even win
rate is 28.6%; the full sample clears it (31.0%) but loses money anyway, because
stops that gap past their level cost more than 1R (worst trade -3.3R in 2026).

### Sizing sensitivity (identical 729 trades)

| Sizing | Net | Return | Max DD | PF |
| --- | ---: | ---: | ---: | ---: |
| 1% risk (EA default) | -$1,762.25 | -17.62% | -39.89% | 0.95 |
| fixed 0.10 lot | +$4,144.10 | +41.44% | -23.58% | 1.11 |
| 1% risk + $7/lot commission | -$3,231.73 | -32.32% | -48.60% | 0.89 |

Risk sizing gives every trade the same 1R; fixed lots weight each trade by its
ATR stop distance. The trades are far from homogeneous: narrow-stop trades
(at or below the $5.84 median) lose 47.0R over 364 trades, wide-stop trades gain
36.9R over 365. So fixed lots mostly bet more on the regime that worked. Take
the fixed-lot positive as a sizing artefact, not as an edge to trade.

## Adaptation: what actually moves the needle

The question was what to change so the LuxAlgo trendline breakout stops losing.
I tested one lever at a time on the same MT5 sample, then the combinations that
survived. Two levers were structural, the rest were noise:

1. **Trend filter.** Replacing `ADX >= 22 + EMA50 slope` with an H4 EMA50 trend
   plus slope filter roughly doubles the trade count (850 -> 1606) and flips
   aggregate R from -23.7 to +50.3. Alone it is still inside the noise
   (t = 0.88), but it removes the `2024 +43R` hole the ADX gate was creating.
2. **Target multiple.** Raising `rr` improves R at *every* filter setting, which
   is what distinguishes a real lever from a fitted cell. R per trade by
   `rr` x volatility floor (full sample, 2022-05 -> 2026-12):

   |  | vol 0 | 0.10% | 0.12% | 0.15% | 0.18% |
   | --- | ---: | ---: | ---: | ---: | ---: |
   | rr 2.0 | 0.006 | 0.003 | 0.027 | 0.035 | -0.017 |
   | rr 2.5 | 0.031 | 0.047 | 0.078 | 0.093 | 0.051 |
   | rr 3.0 | 0.051 | 0.087 | 0.104 | 0.121 | 0.073 |
   | rr 3.5 | 0.062 | 0.113 | 0.126 | 0.137 | 0.083 |
   | rr 4.0 | 0.067 | 0.122 | **0.138** | 0.158 | 0.106 |
   | rr 5.0 | 0.091 | 0.143 | 0.165 | 0.186 | 0.134 |

   The surface is smooth and monotone in `rr`; the volatility floor helps up to
   ~0.15% then decays. `trend_vol` sits on the middle of the plateau, not on the
   maximum.

3. **Not a lever: breakeven/trailing.** With the old ADX entries, turning
   `use_breakeven` and `use_trailing` off improved results from -23.7R to +6.0R,
   which looks like the management rules were the problem. They were not: with
   the H4 filter in place, turning them off changes 2.5R results from +66.3R to
   +65.6R. The rules were compensating for bad entries. Left at the EA defaults.

### Preset results (2022-05 -> 2026-12, 99,832 bars, 1% risk)

| Preset | Trades | Total R | R/trade | t | Return | Max DD | PF | Win% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ea_default` | 850 | -23.7 | -0.028 | -0.58 | -29.8% | -44.4% | 0.91 | 30.5 |
| `trend_vol` | 849 | **+117.2** | +0.138 | **+2.43** | **+182.2%** | **-18.1%** | 1.19 | 32.7 |
| `swing` | 322 | +75.7 | +0.235 | **+3.39** | +103.0% | **-9.0%** | 1.65 | 42.5 |

`trend_vol` on the 2023-01 -> 2026-12 window (754 trades): net **+$18,612
(+186.1%)**, PF 1.207, win 32.9%, max drawdown **-$4,732 (-18.2%)**
(2025-11-18 -> 2026-01-20), Sharpe 1.31, exposure 9.7%, 26/48 positive months,
11-trade worst losing streak, 677 stop exits / 77 target exits. The top five
trades are only **5.2%** of gross profit, so it is not a handful of outliers.

2026 standalone from a fresh $10,000: **+$2,059.76 (+20.6%)**, PF 1.10,
DD -13.4%, 345 trades, 7/12 positive months.

### Why `swing` is not the recommendation

`swing` has the best risk profile (max DD -9%, 42.5% win rate) but it is a
different product: the structural stop sits at the last confirmed pivot, so
stops are 1.5-4% wide, median hold is 0.7 days and the longest trade ran
**200 days**. It parks capital and cannot be compared with an intraday
breakout. Its 2022 slice is also slightly negative (-2.4%).

### Honest status

`trend_vol` is in-sample. The grid above is ~40 configurations on one broker
feed, so t = 2.43 (p ~ 0.02 unadjusted) would be roughly p ~ 0.3 after a
multiple-testing correction. The only untouched window is 2022-05 -> 2022-12,
where it returns **+2.2%** over 94 trades (PF 1.04): not a loss, not a proof.
Treat it as a hypothesis to forward-test, not an edge. Swap/financing is still
unmodelled; `trend_vol` holds are short enough (median 0.07 days) that it
matters less than for `swing`, whose 40 lot-nights would cost about $400-1,200
at $10-30 per lot per night.

## Tests

```bash
python -m pytest -p no:faulthandler \
  tests/unit/test_trendline_signals.py \
  tests/unit/test_trendline_sim.py \
  tests/unit/test_trendline_data.py \
  tests/unit/test_trendline_presets.py \
  tests/unit/test_trendline_job.py \
  tests/unit/test_architecture.py -q
```

Coverage includes ATR/pivot confirmation, future-bar causality, rolling-replay
parity with a slice recomputation, the trendline state machine, risk/fixed
sizing, ATR/swing/candle stops, SL-before-TP resolution, gap fills, slippage and
commission, breakeven/trailing direction, deterministic repeated runs, forced
end-of-data close, loader sorting/deduplication/filtering, and that every preset
only changes the fields it documents.

## Limitations

- Bar-resolution trailing is not tick-identical to the EA.
- No swap, financing, requote, or broker rejection modelling.
- No session filter, news filter, or multi-symbol portfolio.
- Ask prices on the MT5 feed are rebuilt from the per-bar spread, not from
  tick-level quotes, so intra-bar ask highs/lows are approximations.
- Stops fill at the level, or at the bar open when the market gaps through it.
  A stop can therefore realise worse than -1R (2026 worst: -$434, about -4.4R).
- Results are feed-dependent. The same 2023-2025 window differs by ~11 points
  between the MT5 and EV feeds, so read single-feed numbers as feed-conditional.
- Clock labels: the MT5 server clock reads 2 h ahead of UTC at pull time and the
  CSV is shifted by that measured offset. The EV archive is 5 h behind the MT5
  clock, i.e. UTC-3 if the MT5 offset is +2. Neither shift changes bar-to-bar
  logic, only the labelling of session times and month edges.
- The last bar of the MT5 pull is still forming, so the final trade's exit is
  provisional.
- `close_on_opposite` is not simulated; the EA default is `false` and the
  backtest therefore ignores opposite signals while a position is open.
- The `trend_vol` preset is selected on the same sample it is measured on. Its
  only untouched window (2022-05 -> 2022-12) is about +2%, so it is a hypothesis
  to forward-test, not evidence of an edge. Multiple-testing is the main risk:
  ~40 configurations were compared.
- `swing` stops sit at the last *confirmed* pivot, so they are 1.5-4% wide and a
  position can stay open for months. Swap, financing and margin lock-up are not
  modelled; at 40 lot-nights the omission is worth roughly $400-1,200.
