# BoomingBulls PDHL — previous-day high/low sweep

Backtest-only strategy for **XAUUSD M15**. Nothing here is wired to the broker,
the MT5 bridge or `ALLOW_LIVE_TRADING`; the engine reads the local bid/ask CSV
and writes artefacts under `reports/pdhl/<run_id>/`.

Name: **BoomingBulls PDHL**
Code: `research/archive/pdhl/`
Stored run: `reports/pdhl/boomingbulls-pdhl-xauusd-m15-2023-2026/`

## Rules, exactly as implemented

| Step | Rule |
| --- | --- |
| Session | Broker-server day (UTC+2, the MT5 gold clock). "Past day" = the previous session present in the feed. |
| Levels | `PDH` = previous session's highest high, `PDL` = previous session's lowest low. |
| Sweep (short) | A bar whose **high > PDH** but **close < PDH** — liquidity taken above the prior high, price rejected back inside. |
| Sweep (long) | A bar whose **low < PDL** but **close > PDL**. |
| Confirmation | Within 6 bars, a bar **closes beyond the sweep bar's extreme** and the **EMA(50) has turned**: rising for longs, falling for shorts (3-bar slope). |
| Entry | Next bar's open. Ask for longs, bid for shorts, plus 2 points slippage. |
| Stop | Sweep window's opposite extreme ± 0.10 × ATR(14). |
| Target | **3R** (always, measured from the filled entry). |
| Trail | Once price is **0.5R** in profit, the stop moves to **50% of the best profit reached**, ratcheting forward only, re-evaluated at each bar close. |
| Position | One at a time; new signals while a trade is open are ignored. |
| Exit priority | If a bar touches both stop and target, the **stop** is assumed hit first (conservative). |

Assumptions I had to fix because the description leaves them open — change the
parameters and re-run if any are wrong:

* **EMA length 50** ("second EMA" was ambiguous): `--ema-period`.
* **Confirmation window 6 bars**: `--confirm-bars`.
* **"Trail at 50%"** read as "lock half of the profit already made, starting at
  0.5R". The alternative reading (move to breakeven at 50% of the way to target)
  is tested in the sensitivity table as `trail 100% @1R`.
* **Day boundary** is the broker server day, not UTC midnight, so "past day"
  matches what the chart shows in MT5.

## Data and costs

| Item | Value |
| --- | --- |
| Feed | `data/15min_time/XAUUSD_15min.csv` (MT5 Elefin-Demo export) |
| Window | 2023-01-03 02:00 → 2026-12-07 18:15 UTC, 85,321 bars |
| Price | Real bid **and** ask columns from the feed (spread is in the data) |
| Slippage | 2 points ($0.02) per side |
| Commission | $0.00/lot |
| Sizing | 1% of current balance, 0.01 lot steps, 100 oz/lot, 1:100 leverage |
| Start balance | $10,000 |

## Result — the rules as specified

| Metric | Value |
| --- | ---: |
| Trades | 406 |
| Net / return | **−$1,938.55 / −19.39%** |
| Profit factor | 0.866 |
| Win rate | 55.91% (227 W / 179 L) |
| Avg win / avg loss | $54.99 / −$80.57 (payoff **0.68**) |
| Expectancy | −$4.77 per trade (−0.05R) |
| Max drawdown | −$2,909.24 / **−27.97%** |
| Sharpe (daily, annualised) | −0.51 |
| Positive months | 20 / 48 |
| Max losing streak | 8 |
| Time in market | 13.7% |
| Avg holding time | 28.9 bars (~7.2 h) |

Year by year: 2023 −$791.53 (107 trades), 2024 −$847.50 (107), 2025 −$344.60
(107), 2026 +$45.08 (85).

The entry idea has signal — 56% of trades finish green — but the **1:3 target
almost never gets paid and the 50% trail turns the average winner into $55
against an $81 average loser**. With a 56% hit rate the breakeven payoff needed
is 0.79; the strategy delivers 0.68. That gap is the whole loss, and it is
structural: the trail closes winners at a fraction of a R while every failed
setup still pays the full −1R stop.

## Sensitivity (in-sample, for diagnosis only)

Same entries, different exit/filter settings. Every row is a full re-simulation
of 2023-01 → 2026-12 on the same feed.

| EMA | Exit rule | Trades | Net | PF | Win % | Max DD % | Sharpe |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 21 | trail 50% @0.5R (spec) | 592 | −382.62 | 0.984 | 58.6 | −18.3 | −0.03 |
| 21 | trail 100% @1R (BE) | 565 | +3,609.87 | 1.099 | 46.7 | −22.3 | 0.64 |
| 21 | no trail (plain 1:3) | 432 | +2,138.52 | 1.060 | 26.6 | −24.9 | 0.36 |
| 50 | **trail 50% @0.5R (spec)** | 406 | **−1,938.55** | 0.866 | 55.9 | −28.0 | −0.51 |
| 50 | trail 100% @1R (BE) | 391 | +732.52 | 1.035 | 45.5 | −14.4 | 0.21 |
| 50 | no trail (plain 1:3) | 315 | −951.56 | 0.952 | 25.1 | −33.5 | −0.10 |
| 100 | trail 50% @0.5R (spec) | 238 | −1,605.03 | 0.821 | 55.5 | −19.5 | −0.56 |
| 100 | trail 100% @1R (BE) | 231 | +1,156.79 | 1.086 | 46.3 | −14.5 | 0.36 |
| 100 | no trail (plain 1:3) | 195 | +2,174.40 | 1.150 | 28.7 | −15.6 | 0.47 |
| 200 | trail 50% @0.5R (spec) | 214 | −99.10 | 0.989 | 56.1 | −10.3 | 0.00 |
| 200 | trail 100% @1R (BE) | 207 | +680.78 | 1.062 | 45.9 | −11.3 | 0.24 |
| 200 | no trail (plain 1:3) | 175 | +4,058.02 | 1.323 | 30.9 | −17.6 | 0.78 |

Confirmation window (EMA 50, spec exits): 3 bars → +$148.19 (308 trades),
6 bars → −$1,938.55 (406), 10 bars → −$2,228.12 (469).

Read this honestly: twelve configurations were run and the best one is the one
that removes the trailing rule. That is **in-sample selection**, not evidence of
an edge. Treat every positive cell as a hypothesis to test on unseen data, not
as a result.

## Verdict

* As specified (1:3 + 50% trail), the strategy **loses money** on this sample and
  draws down 28% while doing it. It is not tradable as-is.
* The sweep + EMA confirmation produces roughly breakeven-to-positive entries
  when the trailing rule is removed (EMA 200: +$4,058, PF 1.32, 31% win rate),
  but that variant has not been validated out of sample either.
* Nothing was tuned to make the headline look good: the stored headline run is
  exactly the rules described, and the sensitivity table is labelled in-sample.

## Run it

```bash
# console
python -m research.archive.pdhl.cli \
  --symbol XAUUSD --start 2023-01-01 --end 2026-12-08

# dashboard: Backtests → New run → preset "BoomingBulls PDHL"
```

`reproduce.sh` inside the stored run prints the exact command for that run.
Overrides that change the tested rules: `--ema-period`, `--ema-slope-bars`,
`--confirm-bars`, `--sweep-buffer-atr`, `--trail-lock`, `--trail-trigger-r`,
`--rr`, plus the cost/sizing flags.

## Tests

```bash
python -m pytest -p no:faulthandler \
  backend/tests/unit/test_pdhl.py backend/tests/unit/test_pdhl_job.py -q
```

`test_pdhl.py` pins the rules: previous-session levels only (no look-ahead),
close-back-inside sweep detection, EMA-turn confirmation, confirmation window,
next-bar entry, 1:3 target on every trade, and the 50% trail ratcheting forward
and never loosening. `test_pdhl_job.py` checks the stored-run artefacts.

## Limitations

* Single in-sample window on one symbol and one timeframe.
* Bar-close trailing: the stop cannot move between closes, so fast reversals
  give back more than 50% of the peak before exiting.
* Intrabar stop/target order is assumed stop-first; real tick order can differ.
* Spread comes from the MT5 export; a wider live spread makes the result worse,
  not better.
* The strategy is **not** implemented in the MQL5 EA — this is research only.
