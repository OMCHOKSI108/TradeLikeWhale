# Trendline Break EA backtest (XAUUSD M15)

Simulation-only port and backtest of the `TrendlineBreakEA.mq5` logic, which is
itself a port of **"Trendlines with Breaks [LuxAlgo]"**.

> Attribution: original Pine indicator (c) LuxAlgo, CC BY-NC-SA 4.0.
> This derivative keeps the attribution, is non-commercial, and is shared under
> the same licence.

No broker adapter, MT5 gateway, live order path, or `ALLOW_LIVE_TRADING` flag is
imported or changed. The simulator only reads CSV history.

The EA inputs are preserved as `--preset ea_default`. Four measured
adaptations live in `strategies/TrendlineBreakTrendVol/python/presets.py`; they and the
evidence behind them are in
[Adaptation](#adaptation-what-actually-moves-the-needle). `trend_vol` and its
siblings block *new* entries on Saturday/Sunday (UTC) while holding an open
position to its stop or target, per the required rule.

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
| No *new* entries Sat/Sun UTC; open trades held to SL/TP | `simulate.run` (`no_trade_weekdays`) |

## Data

Two XAUUSD M15 files sit side by side. The loader prefers the MT5 file when a
run asks for `XAUUSD`; the EV file stays for reproducing the earlier numbers.

| File | Source | Range | Bars | Median spread |
| --- | --- | --- | ---: | ---: |
| `data/15min_time/XAUUSD_15min.csv` | MT5 terminal bridge (Elefin-Demo) | 2022-04-27 → 2026-12-07 | 100,000 | $0.10 |
| `data/15min_time/XAUUSD#_15min.csv` | EV Trading Labs public feed | 2023-01-02 → 2025-12-31 | 70,915 | $0.39 |

Both use `ts,open,high,low,close,volume,ask_open,ask_high,ask_low,ask_close`.

Only M15 files are shipped. For the timeframe sweep, `feed.load_bid_ask` builds
`30min`, `1h`, `2h` and `4h` bars on demand by aggregating the M15 OHLC and
bid/ask columns on UTC clock boundaries (`origin="epoch"`, left-labelled). The
resampled frame is what the simulator and the stored run see, so a stored M30
run is reproducible from the same M15 CSV without a new export.

### MT5 (primary)

```bash
python -m strategies.TrendlineBreakTrendVol.python.fetch_mt5 \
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
- **Provenance:** `python -m strategies.TrendlineBreakTrendVol.python.fetch_data --years 2023 2024 2025`.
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

Defaults mirror the original EA inputs: `length=14`, ATR slope `1.0`,
`sl_mode=atr`, `sl_atr_mult=1.5`, `rr=2.5`, ADX+EMA filter (`ADX >= 22`,
+DI/-DI agreement, EMA 50 slope over 5 bars), breakeven at `1R`, trailing from
`1.5R` at `1.5 x ATR`. See `strategies/TrendlineBreakTrendVol/python/params.py` for every
field.

`--preset` selects one of the named sets in
`strategies/TrendlineBreakTrendVol/python/presets.py`; individual flags still override it.

| Preset | What it changes | Purpose |
| --- | --- | --- |
| `ea_default` | nothing | faithful port, use this to audit the original EA |
| `trend_vol` | `trend_filter=htf_ema`, `rr=5.0`, `min_atr_pct=0.12`, `no_trade_weekdays=(5,6)` | best return fit, M15 |
| `trend_vol_balanced` | same as `trend_vol` with `rr=3.5` | lower-risk fit, M30 |
| `raw_pine` | `trend_filter=off`, `min_atr_pct=0.0`, `rr=3.5`, `no_trade_weekdays=(5,6)` | the LuxAlgo breaks with no filter, best fit M30 |
| `swing` | `trend_filter=htf_ema`, `sl_mode=swing` | low-frequency structural-stop variant |

### The EA now ships `trend_vol`

`research/catalog/LuxAlgoV1/mql5/strategy_v1.mq5` (version 1.12) defaults to `InpTrendFilter=TF_HTF_EMA`,
`InpRR=5.0`, `InpMinAtrPct=0.12` and `InpNoWeekendTrades=true`. That is
behaviourally the same as `--preset trend_vol`:

- H4 EMA50 with a 5-bar slope check, read from the last *closed* HTF bar.
- `ATR(14) / close * 100 >= 0.12`, evaluated on the signal bar.
- An unreadable ATR blocks the entry, matching the backtest's non-finite-ATR
  handling.
- No *new* entries on Saturday or Sunday (UTC). An open position is not
  flattened: its stop and target stay live at the broker. The EA tests
  `TimeGMT()`, not the server clock, because a UTC+2/+3 server would move the
  Friday/Saturday boundary.
- `OnInit` rejects an HTF timeframe that is not actually above the chart.

To recover the original 1.00 behaviour: `TF_ADX_EMA`, `InpRR=2.5`,
`InpMinAtrPct=0`, `InpNoWeekendTrades=false`. For the M30 lower-risk fit set
`InpRR=3.5` and run the EA on a 30-minute chart. Only the entry/exit defaults
changed; the signal state machine, sizing, and trade handling are untouched.

## Run

```bash
# Full sample on the MT5 feed, up to the latest closed bar
python -m strategies.TrendlineBreakTrendVol.python.cli \
  --symbol XAUUSD --timeframe 15min \
  --start 2023-01-01 --end 2026-12-08 \
  --out reports/trendline_xauusd_m15_mt5

# 2026 in isolation, starting from a fresh 10,000 balance
python -m strategies.TrendlineBreakTrendVol.python.cli \
  --symbol XAUUSD --timeframe 15min \
  --start 2026-01-01 --end 2026-12-08 \
  --out reports/trendline_xauusd_2026_ytd

# Adaptation preset (writes to reports/trendline/xauusd-.../)
python -m strategies.TrendlineBreakTrendVol.python.cli --preset trend_vol \
  --symbol XAUUSD --start 2023-01-01 --end 2026-12-08

# Lower-risk fit: M30 is resampled from the same M15 file
python -m strategies.TrendlineBreakTrendVol.python.cli --preset trend_vol_balanced \
  --symbol XAUUSD --timeframe 30min \
  --start 2023-01-01 --end 2026-12-08
```

`--timeframe` accepts `15min` (the shipped file) plus `30min`, `1h`/`1hr`,
`2h` and `4h`/`4hr`, all resampled from the M15 feed on UTC clock boundaries.

Add `--no-write` for console output only or `--json` for the full summary.
Useful overrides: `--rr`, `--risk-percent`, `--fixed-lot`, `--no-use-risk`,
`--sl-mode`, `--trend-filter`, `--adx-min`, `--initial-balance`,
`--slippage-points`, `--commission-per-lot`, `--max-spread-points`,
`--min-atr-pct`, `--confirm-atr`, `--max-risk-atr`, `--breakeven-r`,
`--trail-start-r`, `--trail-atr-mult`, `--no-use-trailing`,
`--allow-buy/--no-allow-buy`, `--no-trade-weekdays 5,6`.

## Outputs

The CLI (`--out`) writes `summary.json`, `monthly.csv`, `trades.csv`,
`equity.csv` and `drawdown.csv`. A dashboard/worker run (`job.py`) writes the
self-contained folder described under *Stored runs and the dashboard* below
(`manifest.json`, `summary.json`, `detail.json`, `trades.csv`, `equity.csv`,
`job.json`, `reproduce.sh`); the monthly table lives inside `summary.json`.

| File | Contents |
| --- | --- |
| `summary.json` | All metrics, assumptions, monthly table, streaks |
| `monthly.csv` | Month, balances, realized PnL, return %, trades, win rate, PF (CLI only) |
| `trades.csv` | Every simulated trade with entry/exit, R, costs, balance |
| `equity.csv` | Per-bar balance, mark-to-market equity, in-position flag |
| `drawdown.csv` | Per-bar drawdown in currency and percent (CLI only) |

Definitions:

- **Monthly return** is realized PnL for trades that *exited* in that month,
  divided by the balance at the start of the month.
- **Max drawdown** uses the per-bar mark-to-market equity curve, not only closed
  trades.
- **Max losing streak** is the longest run of consecutive negative net trades.

## Stored runs and the dashboard

The same engine is exposed through the dashboard so a run can be launched and
inspected without the CLI. `strategies/TrendlineBreakTrendVol/python/job.py` runs one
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
2. `backend/worker/research/jobs.py` dispatches it to
   `strategies.TrendlineBreakTrendVol.python.job.run_job`, which reads the local CSV and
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

Symbols are gated on `backtester/contract_specs.py`. Only XAUUSD,
BTCUSD and ETHUSD have a verified contract size/point/leverage there; the API
rejects anything else rather than guessing a contract size and silently
producing wrong PnL. BTCUSD and ETHUSD feeds are bid-only, so their ask is
rebuilt from the documented fractional spread and the manifest records that.

`reports/trendline/` is run output, not source: each run is self-contained
(including `job.json` and `reproduce.sh`), so deleting a folder only loses that
run's stored numbers, never the code needed to regenerate them.

Stored trendline runs (`GET /api/research/backtests`; the dashboard lists them
newest first):

| Run id | Preset | TF | Window | Trades | Win% | PF | Return | Max DD |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `xauusd-m15-ea-default-2023-2026` | `ea_default` | 15min | 2023-01..2026-12 | 729 | 31.0 | 0.95 | -17.6% | -39.9% |
| `xauusd-m15-trend-vol-2022-2026` | `trend_vol` | 15min | 2022-05..2026-12 | 844 | 32.8 | 1.24 | +246.1% | -21.5% |
| `xauusd-m15-trend-vol-2023-2026` | `trend_vol` | 15min | 2023-01..2026-12 | 749 | 33.0 | 1.24 | +228.5% | -21.2% |
| `xauusd-m15-trend-vol-2026-ytd` | `trend_vol` | 15min | 2026-01..2026-12 | 340 | 30.3 | 1.16 | +35.0% | -13.4% |
| `xauusd-m30-trend-vol-balanced-2023-2026` | `trend_vol_balanced` | 30min | 2023-01..2026-12 | 591 | 35.2 | 1.32 | +163.6% | -14.4% |
| `xauusd-m30-raw-pine-2023-2026` | `raw_pine` | 30min | 2023-01..2026-12 | 1,330 | 31.9 | 1.10 | +116.4% | -22.9% |

Each of these starts from a fresh $10,000. The 2023-01 runs begin after the
2022 warm-up, so their trade counts differ from the 2022-05 grids and from the
`...-2022-2026` run above, which is the exact sample used in those grids.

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
   maximum. The cells include the Sat/Sun entry rule; continuous trading moves
   the M15 RR 5.0 cell by less than 0.01 R, so the surface is directly comparable.

3. **Not a lever: breakeven/trailing.** With the old ADX entries, turning
   `use_breakeven` and `use_trailing` off improved results from -23.7R to +6.0R,
   which looks like the management rules were the problem. They were not: with
   the H4 filter in place, turning them off changes 2.5R results from +66.3R to
   +65.6R. The rules were compensating for bad entries. Left at the EA defaults.

### Preset results (2022-05 -> 2026-12, 1% risk)

| Preset | TF | Trades | Total R | R/trade | t | Return | Max DD | PF | Win% |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ea_default` | 15min | 850 | -23.7 | -0.028 | -0.58 | -29.8% | -44.4% | 0.91 | 30.5 |
| `trend_vol` (RR 5.0) | 15min | 844 | **+139.2** | +0.165 | **+2.75** | **+246.1%** | **-21.5%** | 1.235 | 32.8 |
| `trend_vol_balanced` (RR 3.5) | 30min | 700 | **+114.1** | +0.163 | **+2.62** | **+176.2%** | **-14.2%** | 1.298 | 34.4 |
| `raw_pine` (RR 3.5) | 30min | 1,558 | +92.6 | +0.059 | +1.49 | +101.4% | -24.2% | 1.085 | 31.5 |
| `swing` | 15min | 322 | +75.7 | +0.235 | **+3.39** | +103.0% | **-9.0%** | 1.65 | 42.5 |

`trend_vol` on the stored 2023-01 -> 2026-12 window (M15, 749 trades): net
**+$22,850 (+228.5%)**, PF 1.242, win 33.0%, max drawdown **-$5,690 (-21.2%)**
(2025-11-18 -> 2026-03-18), Sharpe 1.43, exposure 10.1%, 27/48 positive months,
10-trade worst losing streak. 2026 standalone from a fresh $10,000: **+$3,494.66
(+35.0%)**, PF 1.16, DD -13.4%, 340 trades, 7/12 positive months.

`trend_vol_balanced` on the same window (M30, 591 trades): **+$16,355 (+163.6%)**,
PF 1.32, win 35.2%, DD **-14.4%**, Sharpe 1.32, 32/48 positive months.

`raw_pine` on the same window (M30, 1,330 trades): **+$11,644 (+116.4%)**,
PF 1.10, win 31.9%, DD -22.9%, Sharpe 0.82 — the break engine alone, no trend or
volatility filter.

### Fitted TP:SL and timeframe

Every cell is a full simulation over 2022-05 -> 2026-12 with the same stops,
sizing, costs and weekend rule; only `rr` and the traded timeframe change. The
H4 trend filter is used on M15/M30/H1 and D1 on H4 (the EA rejects a filter that
is not above the chart).

Best RR per timeframe, ranked by net profit:

| Engine | TF | RR | Trades | Win% | PF | Net | Return | Max DD | t |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `trend_vol` | `15min` | **5** | 844 | 32.8% | 1.235 | +$24,608 | +246.1% | -21.5% | +2.75 |
| `trend_vol` | `30min` | **3.5** | 700 | 34.4% | 1.298 | +$17,619 | +176.2% | -14.2% | +2.62 |
| `trend_vol` | `1h` | **5** | 432 | 35.0% | 1.242 | +$8,020 | +80.2% | -14.3% | +1.91 |
| `trend_vol` | `4h` | **3.5** | 117 | 36.8% | 1.395 | +$2,256 | +22.6% | -12.4% | +1.62 |
| `raw_pine` | `15min` | **5** | 3111 | 30.3% | 0.984 | -$1,980 | -19.8% | -68.3% | +0.30 |
| `raw_pine` | `30min` | **3.5** | 1558 | 31.4% | 1.085 | +$10,135 | +101.3% | -24.2% | +1.49 |
| `raw_pine` | `1h` | **6** | 786 | 32.4% | 1.121 | +$8,016 | +80.2% | -27.2% | +1.56 |
| `raw_pine` | `4h` | **2.5** | 221 | 31.7% | 1.089 | +$971 | +9.7% | -14.8% | +0.51 |

Return % surface, `trend_vol` (filters on):

| TF | RR 1 | RR 1.5 | RR 2 | RR 2.5 | RR 3 | RR 3.5 | RR 4 | RR 4.5 | RR 5 | RR 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `15min` | +12.8% | +15.1% | +19.5% | +76.8% | +116.8% | +162.1% | +182.0% | +213.8% | +246.1% | +201.3% |
| `30min` | +14.8% | +36.2% | +49.2% | +98.3% | +115.7% | +176.2% | +161.9% | +163.5% | +167.8% | +162.2% |
| `1h` | +21.1% | +53.1% | +67.9% | +67.8% | +59.0% | +61.7% | +58.2% | +71.3% | +80.2% | +79.9% |
| `4h` | -0.1% | +10.2% | +17.9% | +21.2% | +20.2% | +22.6% | +20.1% | +19.0% | +19.7% | +20.3% |

Return % surface, `raw_pine` (filters off):

| TF | RR 1 | RR 1.5 | RR 2 | RR 2.5 | RR 3 | RR 3.5 | RR 4 | RR 4.5 | RR 5 | RR 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `15min` | -75.5% | -63.3% | -62.3% | -58.4% | -54.6% | -41.2% | -30.8% | -24.2% | -19.8% | -21.3% |
| `30min` | -25.6% | -8.3% | +5.0% | +26.7% | +32.2% | +101.3% | +88.8% | +73.3% | +74.1% | +73.2% |
| `1h` | +16.2% | +20.9% | +34.7% | +49.0% | +66.7% | +59.3% | +57.8% | +67.6% | +72.7% | +80.2% |
| `4h` | -11.5% | -6.1% | +3.5% | +9.7% | +2.9% | +5.3% | +1.4% | +3.7% | +5.6% | +6.6% |

Max drawdown %, `trend_vol`:

| TF | RR 1 | RR 1.5 | RR 2 | RR 2.5 | RR 3 | RR 3.5 | RR 4 | RR 4.5 | RR 5 | RR 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `15min` | -22.6% | -24.2% | -30.4% | -24.4% | -19.9% | -19.7% | -18.1% | -21.0% | -21.5% | -22.5% |
| `30min` | -19.4% | -26.6% | -23.2% | -12.6% | -14.6% | -14.2% | -14.4% | -13.9% | -13.6% | -12.8% |
| `1h` | -14.5% | -13.0% | -13.3% | -13.0% | -11.4% | -11.8% | -13.9% | -14.1% | -14.3% | -14.6% |
| `4h` | -11.3% | -9.0% | -10.7% | -11.9% | -12.9% | -12.4% | -12.5% | -13.5% | -13.2% | -13.8% |

What the grid says:

- The raw LuxAlgo breaks lose at every target on M15 and are marginal on H1
  until RR ~2. M30 is the only raw timeframe with a clear step (RR 2.5 -> 3.5).
  The trend/volatility filters are what make the M15 chart usable.
- On M15 `trend_vol` improves monotonically with RR up to 5.0, then flattens and
  decays at 6.0. On M30 the plateau starts earlier (3.5) and is flat to 6.0, so
  5.0 is a fitted point on a broad plateau, not a cliff edge.
- M15 has the highest absolute return; M30 has the best PF and drawdown
  (1.30, -14.2%) with a similar t-stat; H1 is the highest win rate among
  profitable fits at RR 1.0-2.0 (35%) but a much smaller absolute return.
- H4 is too thin (117-227 trades) to be a recommendation, even though its win
  rate looks best.

### Weekend no-trade zone (entries only)

`trend_vol` blocks *new* entries on Saturday/Sunday (UTC). An open trade is not
flattened: its stop and target stay live, so a Friday position can run through
the weekend and exit on Monday (or gap through the stop). The rule is nearly
free under this form:

| Config | Rule | Trades | Win% | PF | Return | Max DD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| M15 RR 5.0 | continuous | 849 | 32.7 | 1.233 | +247.4% | -21.5% |
| M15 RR 5.0 | **no new Sat/Sun** | 844 | 32.8 | 1.235 | +246.1% | -21.5% |
| M30 RR 3.5 | continuous | 701 | 34.5 | 1.312 | +185.0% | -11.3% |
| M30 RR 3.5 | **no new Sat/Sun** | 700 | 34.4 | 1.298 | +176.2% | -14.2% |

Only 1-5 entries are removed over four and a half years, so the difference is
noise rather than edge. It is kept because the constraint is explicit. The
earlier "flatten before the weekend" variant cost ~45 points of return; holding
the position keeps M15 within 1.3 points of continuous trading and M30 within
~9 points (the M30 drawdown also widens from -11.3% to -14.2%, because a held
position can gap through its stop on the Monday open).

### Monthly results

`trend_vol` M15 RR 5.0, full sample, last 12 months (2026-01 -> 2026-12-07).
Figures come from the 2022-05 run, so the dollar amounts reflect the equity
curve grown since 2022, not a fresh $10,000:

| Month | Trades | Wins | Win% | Net | R | PF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-01 | 31 | 8 | 25.8% | +1,157.20 | +5.16 | 1.24 |
| 2026-02 | 31 | 5 | 16.1% | -1,420.75 | -5.43 | 0.72 |
| 2026-03 | 29 | 8 | 27.6% | +1,313.50 | +5.47 | 1.30 |
| 2026-04 | 33 | 11 | 33.3% | +922.10 | +4.25 | 1.19 |
| 2026-05 | 29 | 6 | 20.7% | -1,946.40 | -7.39 | 0.66 |
| 2026-06 | 31 | 13 | 41.9% | +3,853.85 | +15.06 | 1.99 |
| 2026-07 | 29 | 7 | 24.1% | -1,025.66 | -3.35 | 0.83 |
| 2026-08 | 33 | 13 | 39.4% | +4,109.13 | +14.43 | 1.86 |
| 2026-09 | 31 | 11 | 35.5% | +1,087.65 | +3.69 | 1.19 |
| 2026-10 | 31 | 8 | 25.8% | -1,405.24 | -4.00 | 0.76 |
| 2026-11 | 27 | 12 | 44.4% | +3,640.68 | +11.41 | 1.81 |
| 2026-12 | 6 | 1 | 16.7% | -1,069.78 | -3.08 | 0.23 |

`trend_vol_balanced` M30 RR 3.5, last 12 months (also from the 2022-05 run,
so the dollars follow the compounded curve):

| Month | Trades | Wins | Win% | Net | R | PF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-01 | 15 | 4 | 26.7% | +227.31 | +1.35 | 1.14 |
| 2026-02 | 17 | 6 | 35.3% | -26.03 | -0.19 | 0.99 |
| 2026-03 | 15 | 4 | 26.7% | -408.81 | -1.77 | 0.81 |
| 2026-04 | 13 | 6 | 46.2% | +784.65 | +3.91 | 1.43 |
| 2026-05 | 14 | 7 | 50.0% | +1,460.98 | +7.23 | 1.91 |
| 2026-06 | 14 | 6 | 42.9% | +2,433.05 | +10.47 | 2.76 |
| 2026-07 | 13 | 3 | 23.1% | -674.06 | -2.57 | 0.71 |
| 2026-08 | 17 | 6 | 35.3% | +2,127.10 | +8.82 | 1.90 |
| 2026-09 | 15 | 5 | 33.3% | +966.46 | +3.65 | 1.38 |
| 2026-10 | 17 | 2 | 11.8% | -2,342.56 | -8.77 | 0.33 |
| 2026-11 | 14 | 6 | 42.9% | +1,510.86 | +5.95 | 1.73 |
| 2026-12 | 1 | 1 | 100.0% | +134.08 | +0.51 |  |

Both configs had a weak 2026-10 and a strong 2026-11; December is a five-day
stub. Month-level results swing by several hundred to a few thousand dollars,
which is the honest scale of a 1%-risk, 10%-exposure strategy.

### Honest status

`trend_vol` is in-sample. This page now contains an 80-cell RR x timeframe grid
on one broker feed, so t = 2.75 (p ~ 0.006 unadjusted) is not a meaningful
significance claim after multiple-testing correction; the grid is a selection
surface, not evidence. The only untouched window is 2022-05 -> 2022-12, where
the fitted M15 configuration returns +6.5% (94 trades, PF 1.11) from a fresh
$10,000: not a loss, not a proof. Treat the
fitted RR and timeframe as hypotheses to forward-test, not an edge. The RR 5.0
choice sits on a plateau (4.5-5.0 nearly tie at M15, 3.5-5.0 at M30/M15), which
is why the lower-risk M30 fit is shipped alongside it rather than declaring a
single winner.

Swap/financing is still unmodelled; `trend_vol` holds are short enough (median
0.07 days) that it matters less than for `swing`.

## Monthly-consistency study ($200 / 50x live account)

The brief was to stop optimising headline return and instead optimise *monthly
consistency* for a $200 account at 50x, on XAUUSD + BTCUSD sharing one pot, and
to persist only what survives walk-forward. This section is the honest result:
**the mandated configuration does not survive, and $200 is too small to trade
the strategy that does.**

### Broker physics

New modules: `broker.py` (lot step, min-lot guardrail, margin, portfolio risk
cap), `portfolio.py` (one shared equity pool across symbols, compound and
fixed-monthly modes), `breaker.py` (O(1) rolling-drawdown circuit breaker),
`monthly_study.py` (walk-forward grid), `monthly_report.py` (month tables).

Costs are in `LIVE_COSTS`:

| Symbol | Contract | Commission | Slippage | Leverage |
| --- | ---: | --- | --- | ---: |
| XAUUSD | 100 | $7 / lot round-turn | 2 points ($0.02) | 50x |
| BTCUSD | 1 | 0.05% round-turn | 0.02% per side | 50x |

Sizing is exact: `lots = risk_money / (stop_distance * contract + commission)`,
floored to 0.01. A trade is skipped when the *minimum* 0.01 lot would risk more
than 3% of equity, when margin level after entry would fall below 150%, or when
total open risk across both symbols would exceed 3%.

The new portfolio engine was verified against the existing single-symbol
`simulate.run` on identical parameters: trades, per-trade PnL and the final
equity curve match to the cent (e.g. XAUUSD 2024: 94 trades, +$2,353.72 both
ways). The engines are interchangeable; differences below are real, not
accounting.

### What failed: the ADX + range/volume gate

The requested `trend_vol_monthly` preset (ADX(14) > 20, H1/H4 EMA(50)
alignment, breakout range > 1.0x ATR **or** volume > 1.1x SMA, 1.2-2.5R,
breakeven at +1R) was swept over M15/M30 x RR x management and validated on
2025-01 -> 2026-12 at a $10,000 balance so that min-lot skipping could not mask
the signal.

| Symbol | TF | Gate | RR | Trades | Win% | PF | Return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| XAUUSD | M15 | ADX + range + volume | 5.0 | 189 | 12.9 | 0.96 | -7.3% |
| XAUUSD | M15 | none | 5.0 | 170 | 12.9 | 0.96 | -6.2% |
| BTCUSD | M15 | ADX + range + volume | 5.0 | 242 | - | 0.67 | -53.1% |
| BTCUSD | M15 | none | 5.0 | 241 | - | 0.93 | -12.6% |

The gate is not neutral — it removes the trades that pay — but it is not the
main problem. Two structural issues dominate.

**1. BTCUSD's 0.05% commission is larger than its edge on intraday timeframes.**
Round-trip cost is 0.09% of notional (0.05% commission + 0.04% slippage). At
1.5% risk with a ~0.5% stop, that is ~$27 per trade on a $10,000 account. M15
gross (zero-cost) PF is 1.00 — there is no edge to pay it with. Cost drag by
timeframe, same window:

| BTCUSD TF | Trades | Gross return | Net return | Cost drag | Gross PF |
| --- | ---: | ---: | ---: | ---: | ---: |
| M15 | 247 | +1.0% | -46.3% | 47.3 pts | 1.00 |
| M30 | 141 | -2.5% | -23.5% | 21.0 pts | 0.98 |
| **H1** | 88 | +28.8% | **+15.0%** | 13.7 pts | **1.35** |
| H4 | 34 | +4.7% | +2.1% | 2.7 pts | 1.16 |

BTC needs H1 or slower for the fixed percentage cost to amortise.

**2. A $200 account cannot place the minimum lot on gold at all.** With a
1.5xATR stop, 0.01 lot, and the 3% cap ($6), the minimum viable balance is set
by the median stop distance:

| Symbol | TF | Median stop | Risk @ 0.01 lot | Min equity for 3% | Signals that fit at $200 |
| --- | --- | ---: | ---: | ---: | ---: |
| XAUUSD | M15 | $10.65 | $10.65 | $355 | 17.8% |
| XAUUSD | M30 | $15.64 | $15.64 | $521 | 4.0% |
| XAUUSD | H1 | $23.24 | $23.24 | $775 | 0.1% |
| XAUUSD | H4 | $47.48 | $47.48 | $1,583 | 0.0% |
| BTCUSD | M15 | $354 | $3.54 | $118 | 86.7% |
| BTCUSD | M30 | $519 | $5.19 | $173 | 63.0% |
| BTCUSD | H1 | $758 | $7.58 | $253 | 27.8% |
| BTCUSD | H4 | $1,560 | $15.60 | $520 | 0.7% |

So the trap closes: at $200 the only tradable combinations are BTC M15/M30 —
precisely the timeframes where commission destroys BTC. Gold, which *has* an
edge, is untradable above M15 and only 18% of M15 signals fit.

### What survived: unfiltered H1

Removing the ADX/range gate and moving to H1 makes both symbols positive in
**train and out-of-sample**:

| Symbol | TF | RR | Management | Train (2024) | OOS (2025-26) |
| --- | --- | ---: | --- | --- | --- |
| XAUUSD | H1 | 5.0 | breakeven +1R | +116.4%, PF 1.51, 213 tr | +101.5%, PF 1.47, 166 tr |
| XAUUSD | M30 | 5.0 | breakeven +1R | +157.6%, PF 1.32, 409 tr | +113.1%, PF 1.29, 267 tr |
| BTCUSD | H1 | 3.5 | 1.5xATR trail from +1R | +6.6%, PF 1.19, 40 tr | +32.7%, PF 1.37, 91 tr |
| BTCUSD | H1 | 5.0 | 1.5xATR trail from +1R | +2.9%, PF 1.09, 40 tr | +33.2%, PF 1.38, 91 tr |

BTC's train window is only 2024-01-30 -> 2024-12-31 (the feed starts there) and
40-57 trades, so its train evidence is thin. Gold's 2025-26 OOS window is a
historic bull run ($2,600 -> $5,300), which flatters any trend system; the 2022-24
train window includes the 2022-23 chop and is the fairer test.

### The $200 result, as requested

Joint account, compound mode, XAU H1 5R breakeven + BTC H1 3.5R trail:

| Month | Start $ | Trades | Win % | Net $ | Return % | PF | Max intra-month DD % | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2025-01 | 200.00 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 19 |
| 2025-02 | 200.00 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 16 |
| 2025-03 | 200.00 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 12 |
| 2025-04 | 200.00 | 1 | 100.0 | +15.59 | +7.79 | 15.59 | 0.00 | min_lot_risk 16 |
| 2025-05 | 215.59 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 17 |
| 2025-06 | 215.59 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 15 |
| 2025-07 | 215.59 | 2 | 50.0 | +11.19 | +5.19 | 2.86 | -3.95 | min_lot_risk 13 |
| 2025-08 | 226.78 | 1 | 100.0 | +17.03 | +7.51 | 17.03 | 0.00 | min_lot_risk 20 |
| 2025-09 | 243.81 | 1 | 0.0 | -6.33 | -2.60 | 0.00 | -4.35 | min_lot_risk 20 |
| 2025-10 | 237.47 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 16 |
| 2025-11 | 237.47 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 18 |
| 2025-12 | 237.47 | 3 | 0.0 | -18.89 | -7.95 | 0.00 | -8.23 | min_lot_risk 18 |
| 2026-01 | 218.59 | 3 | 66.7 | +26.92 | +12.32 | 4.58 | -2.97 | min_lot_risk 13 |
| 2026-02 | 245.51 | 1 | 0.0 | -7.10 | -2.89 | 0.00 | -2.89 | min_lot_risk 18 |
| 2026-03 | 238.41 | 2 | 100.0 | +20.09 | +8.43 | 20.09 | -3.36 | min_lot_risk 12 |
| 2026-04 | 258.50 | 3 | 33.3 | -13.01 | -5.03 | 0.14 | -7.69 | min_lot_risk 15 |
| 2026-05 | 245.49 | 7 | 14.3 | -30.99 | -12.62 | 0.17 | -12.62 | min_lot_risk 8 |
| 2026-06 | 214.50 | 5 | 20.0 | -5.38 | -2.51 | 0.76 | -9.76 | min_lot_risk 12 |
| 2026-07 | 209.12 | 4 | 75.0 | +16.83 | +8.05 | 5.67 | -3.99 | min_lot_risk 10 |
| 2026-08 | 225.95 | 8 | 12.5 | -14.90 | -6.59 | 0.40 | -11.15 | min_lot_risk 10 |
| 2026-09 | 211.06 | 1 | 0.0 | -5.95 | -2.82 | 0.00 | -2.82 | min_lot_risk 18 |
| 2026-10 | 205.11 | 2 | 0.0 | -6.84 | -3.34 | 0.00 | -5.94 | min_lot_risk 14, no-trade day 1 |
| 2026-11 | 198.27 | 1 | 100.0 | +14.52 | +7.32 | 14.52 | -1.64 | min_lot_risk 17 |
| 2026-12 | 212.79 | 0 | 0.0 | +0.00 | +0.00 | 0.00 | 0.00 | min_lot_risk 6 |

45 trades in 24 months, **8 months with zero trades**, +6.4%, worst month
-12.6%, positive months 29.2%. 353 signals were rejected because 0.01 lot risked
more than $6. This is not a strategy result; it is an account-too-small result.

### The same strategy at $1,000

| Month | Start $ | Trades | Win % | Net $ | Return % | PF | Max intra-month DD % | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2025-01 | 1000.00 | 17 | 29.4 | +44.64 | +4.46 | 1.40 | -8.04 | — |
| 2025-02 | 1044.64 | 14 | 28.6 | +17.48 | +1.67 | 1.25 | -5.91 | — |
| 2025-03 | 1062.12 | 10 | 40.0 | +9.84 | +0.93 | 1.19 | -7.93 | — |
| 2025-04 | 1071.96 | 12 | 33.3 | +128.30 | +11.97 | 2.23 | -5.85 | min_lot_risk 1, portfolio_risk 3 |
| 2025-05 | 1200.26 | 15 | 26.7 | -36.12 | -3.01 | 0.71 | -9.53 | portfolio_risk 1 |
| 2025-06 | 1164.14 | 11 | 18.2 | -2.49 | -0.21 | 0.98 | -11.20 | portfolio_risk 1 |
| 2025-07 | 1161.64 | 13 | 30.8 | +67.42 | +5.80 | 1.77 | -3.72 | — |
| 2025-08 | 1229.06 | 16 | 12.5 | -140.65 | -11.44 | 0.16 | -11.44 | — |
| 2025-09 | 1088.42 | 19 | 47.4 | +229.49 | +21.09 | 2.65 | -5.59 | — |
| 2025-10 | 1317.91 | 15 | 40.0 | +210.40 | +15.96 | 2.77 | -7.11 | — |
| 2025-11 | 1528.31 | 16 | 31.2 | -90.07 | -5.89 | 0.48 | -8.47 | portfolio_risk 2 |
| 2025-12 | 1438.25 | 18 | 22.2 | -52.74 | -3.67 | 0.68 | -8.54 | portfolio_risk 3 |
| 2026-01 | 1385.50 | 14 | 57.1 | +855.56 | +61.75 | 8.74 | -5.36 | portfolio_risk 2 |
| 2026-02 | 2241.07 | 11 | 45.5 | -70.12 | -3.13 | 0.62 | -7.95 | min_lot_risk 1 |
| 2026-03 | 2170.94 | 14 | 35.7 | +144.07 | +6.64 | 1.52 | -8.17 | — |
| 2026-04 | 2315.02 | 16 | 43.8 | +280.61 | +12.12 | 1.96 | -5.10 | — |
| 2026-05 | 2595.62 | 14 | 14.3 | -106.49 | -4.10 | 0.59 | -7.23 | — |
| 2026-06 | 2489.13 | 15 | 40.0 | +250.88 | +10.08 | 1.98 | -6.99 | — |
| 2026-07 | 2740.01 | 13 | 23.1 | -116.76 | -4.26 | 0.54 | -7.98 | — |
| 2026-08 | 2623.25 | 15 | 26.7 | +93.47 | +3.56 | 1.30 | -8.12 | — |
| 2026-09 | 2716.72 | 18 | 16.7 | -129.40 | -4.76 | 0.69 | -10.65 | — |
| 2026-10 | 2587.32 | 16 | 31.2 | +80.95 | +3.13 | 1.29 | -5.19 | no-trade day 1 |
| 2026-11 | 2668.27 | 18 | 55.6 | +571.13 | +21.40 | 4.06 | -4.19 | — |
| 2026-12 | 3239.40 | 6 | 33.3 | +156.59 | +4.83 | 2.47 | -2.56 | — |

346 trades, PF 1.55, +239.6%, max drawdown -13.9%, positive months 62.5%,
worst month -11.4%. Note how lumpy it is: 2026-01 alone is +61.8% while
2025-08 is -11.4%. That is the honest shape of a 5R trend system.

### Verdict against the stated gates

| Gate | Target | Best achieved | Pass |
| --- | --- | --- | --- |
| Positive months | >= 75% | 66.7% | No |
| Worst month | >= -8% | -8.5% | No |
| Profit factor | > 1.35 | 1.57 | Yes |
| Walk-forward (train + OOS both > 0) | required | yes (H1 unfiltered) | Yes |

Risk 1.0% at $1,000 gets closest (green 66.7%, worst -8.53%): still two gates
short. No configuration in the sweep met all three, and the mandated
`trend_vol_monthly` gate failed outright.

### What this means

1. **Do not fund $200 for this.** At 0.01 minimum lots and a 1.5xATR stop, gold
   needs ~$775 for H1 and ~$355 for M15; BTC needs ~$253 for H1. $200 leaves
   8 idle months out of 24.
   ~$1,000; ~$500 gives a marginal version (PF 1.21, green 62.5%).
2. **Drop the ADX/range/volume gate.** It was the brief's headline addition and
   it is negative in every test. The `trend_vol` volatility floor (0.12% ATR) is
   harmless but also inactive on H1, where ATR is already far above it.
3. **Trade BTC on H1 or slower only.** At 0.05% round-turn, M15/M30 commission
   exceeds BTC's intraday edge.
4. **`trend_vol_monthly` is not shipped.** It stays in `presets.py` for
   reproducibility, marked REJECTED, and is not exposed in the API or the
   dashboard preset list.

The monthly-consistency target is a good idea that this data does not support:
62-67% green months and an -8.5% to -11.4% worst month is what the strategy
delivers. Anything claiming 75% green months on this sample is overfit.

## Tests

```bash
python -m pytest -p no:faulthandler \
  backend/tests/unit/test_trendline_signals.py \
  backend/tests/unit/test_trendline_sim.py \
  backend/tests/unit/test_trendline_data.py \
  backend/tests/unit/test_trendline_presets.py \
  backend/tests/unit/test_trendline_broker.py \
  backend/tests/unit/test_trendline_job.py \
  backend/tests/unit/test_architecture.py -q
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
- No session filter and no news filter: the only time gate is the Sat/Sun
  no-trade zone. Intraday session edges (Asia/London/NY) are not modelled.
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
