# Luxalgo

## Source

The authoritative source supplied for this bundle is
`pinescript/luxalgo.pine`, licensed by its author under CC BY-NC-SA 4.0.

## Signal contract

The Python runtime at `python/luxalgo.py` confirms `ta.pivothigh` and `ta.pivotlow` using `length`
closed candles, maintains the Pine upper and lower trendline state, and emits
an entry only when the corresponding breakout state changes from `0` to `1`.
Signals are evaluated on the last fully closed candle; the current incomplete
candle is never used for an entry decision.

`backpaint` affects the Pine display offset only. It does not alter the
non-repainting Python signal calculation.

## Execution boundary

This bundle provides signals only. The existing broker execution and risk
management layers remain responsible for order sizing, protective exits, and
paper/live safety. The bundle is draft-only and all symbol presets are disabled.

## Tuned protective exits (2026-12-14)

SL/TP are engine settings (`sl_atr`, `tp_atr`), not signal settings. Tuning them
changes no entry or exit *signal*: `pinescript/luxalgo.pine` and
`python/luxalgo.py` are untouched, and the BUY/SELL logic is identical to the
draft bundle. The engine already exposes both knobs, so no code change was
required.

Baseline (`sl_atr 1.5`, `tp_atr 2.0`, 5% risk, `weekon: true`) lost $663.93 on
15min over 522 trades. Sweeping stops of 1–16 ATR against risk/reward of 1–20
shows that only wide stops clear the ~11.4 bps round-trip friction:

| TF | sl_atr | tp_atr | RR | Trades | Win % | PF | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15min | 5 | 25 | 5 | 63 | 25.4% | 1.24 | +$50.34 |
| 15min | 5 | 40 | 8 | 48 | 22.9% | 1.33 | +$55.66 |
| 15min | 5 | 60 | 12 | 45 | 22.2% | 1.60 | +$94.52 |
| 15min | 5 | 100 | 20 | 36 | 22.2% | 1.84 | +$106.48 |
| 15min | 8 | 64 | 8 | 37 | 18.9% | 1.06 | +$7.44 |
| 15min | 12 | 96 | 8 | 20 | 40.0% | 2.07 | +$52.72 |
| 5min | 5 | 100 | 20 | 86 | 12.8% | 1.47 | +$140.73 |
| 5min | 8 | 64 | 8 | 58 | 22.4% | 1.41 | +$75.47 |
| 5min | 8 | 96 | 12 | 73 | 15.1% | 0.93 | −$19.19 |
| 5min | 12 | 144 | 12 | 46 | 17.4% | 0.95 | −$8.61 |

Every saved run uses `--risk-percent 5 --max-loss-per-trade 5
--initial-balance 100 --monthly-reset-balance 100 --broker delta --weekon`.
Leverage is venue 100x; deployed exposure is 5.2x median (15min) and 6.9x
median (5min) because the wider stop shrinks position size.

**This is not a validated edge.** A walk-forward split (Apr–Sep train, Oct–Dec
test) flips sign for most cells:

| TF | sl/rr | Full | Train | Test |
| --- | --- | ---: | ---: | ---: |
| 15min | 5 / 5 | +$50.34 | −$19.57 | +$67.62 |
| 15min | 5 / 8 | +$55.66 | +$50.04 | +$3.01 |
| 15min | 5 / 20 | +$106.48 | +$115.36 | −$13.01 |
| 5min | 5 / 20 | +$140.73 | +$162.85 | −$28.21 |
| 5min | 8 / 8 | +$75.47 | +$0.95 | +$72.13 |

Only 15min `sl_atr 5 / tp_atr 40` stays positive in both halves, and it is
+$3.01 out-of-sample. Its bootstrap 95% CI for total net is
[−$93.9, +$234.2], it needs the top 10% of trades to be positive, and its RR-8
target fires on only 4 of 48 trades (35 stops, 9 month-end closes). The 5min
grid has no coherent region: adjacent cells flip between +$75 and −$19.

Reproduce:

```bash
python3 -m backtester.advanced.cli --strategy Luxalgo --symbol XAUTUSD \
  --timeframe 15min --weekon --broker delta \
  --stop-atr-mult 5 --risk-reward 8 \
  --initial-balance 100 --monthly-reset-balance 100 \
  --risk-percent 5 --max-loss-per-trade 5
```

Treat the tuned presets as a research result on one 8-month sample, not as a
reason to enable the bundle.

## Managed exits: breakeven + trailing (2026-12-14)

This scheme needs no code change either. `backtester/advanced/execution.py`
already routes every open position through `managed_stop`, so the behaviour is
driven entirely by parameters:

| Request | Parameter | Value |
| --- | --- | --- |
| Stop to cost after 50% of the target | `breakeven_r` | `0.5 x RR` |
| Start trailing after 75% of the target | `trail_start_r` | `0.75 x RR` |
| Trailing distance | `trail_atr_mult` | `1.0` ATR |
| Max loss per trade | `risk_percent` / `max-loss-per-trade` | 4–6 on a $100 balance |

Cells tested: SL 3/5/8 ATR x RR 1.5/2/3/4/6/8 x trail 1.0/1.5 ATR, all with
`weekon: true` and $5 risk. Positive full-sample cells were then checked on three
time folds:

| TF | SL | TP | RR | Trades | Win | PF | Net | DD | Apr–Jun / Jul–Sep / Oct–Dec |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 15min | 8 | 24 | 3 | 55 | 34.5% | 1.41 | +$54.08 | 28.0% | +0.20 / +39.59 / +17.68 |
| 15min | 8 | 12 | 1.5 | 93 | 45.2% | 1.28 | +$48.68 | 22.4% | +19.47 / −7.13 / +17.08 |
| 5min | 8 | 64 | 8 | 68 | 25.0% | 1.38 | +$86.66 | 38.9% | +52.08 / +16.83 / +23.59 |

**Best fit: 5min, SL 8 ATR / TP 64 ATR (RR 8).** It is the only cell that is
positive in all three time folds and also has a positive neighbourhood average
(+$34 across RR 6/8 at both trail widths); nearly every other cell is a lone
spike surrounded by losses. Worst trade −$5.00, average win $18.50, median
leverage 5.5x (max 18.5x).

The risk band behaves as expected on the same 68 trades: 4% → +$72.80 (DD 32%),
5% → +$86.66 (DD 39%), 6% → +$97.84 (DD 45%).

Caveats that still apply: bootstrap 95% CI is [−$83, +$273]; removing the top 10%
trades gives −$77.44; and because RR 8 puts the breakeven trigger at 4R, the
management rarely engages (only 9 trailing exits and 1 target in 68 trades). The
15min RR 1.5 cell has the best drawdown and the highest win rate, but its average
win is $5.35, below the $6 per-trade goal.

Reproduce the best fit:

```bash
python3 -m backtester.advanced.cli --strategy Luxalgo --symbol XAUTUSD \
  --timeframe 5min --weekon --broker delta \
  --stop-atr-mult 8 --risk-reward 8 \
  --parameters '{"use_breakeven":true,"breakeven_r":4.0,"breakeven_points":0.0,
                 "use_trailing":true,"trail_start_r":6.0,
                 "trail_atr_mult":1.0,"trail_step_points":0.0}' \
  --initial-balance 100 --monthly-reset-balance 100 \
  --risk-percent 5 --max-loss-per-trade 5
```

<!-- backtest-stats:start -->
## Backtest Stats

| Mode | Symbol | TF | Broker | Period | Trades | Win % | PF | Net P&L | Return % | Max DD % | Costs | Run ID | Trades CSV |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| advanced | XAUTUSD | 15min | delta | 2026-04-17..2026-12-14 | 93 | 45.2% | 1.28 | $48.68 | 5.41% | 22.38% | $34.69 | `1f9e9cedc563` | `trades/luxalgo_xautusd_15min_advanced.csv` |
| advanced | XAUTUSD | 5min | delta | 2026-04-17..2026-12-14 | 68 | 25.0% | 1.38 | $86.66 | 9.63% | 38.95% | $45.24 | `07990f1f2ebd` | `trades/luxalgo_xautusd_5min_advanced.csv` |
<!-- backtest-stats:end -->
