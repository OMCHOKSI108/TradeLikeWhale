# Archived simple-backtest trades

These are the mandatory trade CSVs from six strategies run through the simple
backtester (`docs/SIMPLE_BACKTEST.md`) on the clean MT5 history in
`data/mt5/history_2016_2026/`. Each strategy has one file per fee regime:

- `*_mt5.csv` — MT5/ECN profile (2 bps spread, 1 bp slippage, $7/lot)
- `*_delta.csv` — Delta profile (5 bps spread, 2 bps slippage, no commission)

They are archived copies of generated output, kept so the trades behind the
numbers can be inspected without rerunning. `simple_backtests/` remains
git-ignored; do not hand-edit these files — regenerate them with the command
below.

These snapshots predate the `points` column. The dashboard derives the signed
point move from `entry_price`/`exit_price` and the contract point size when a
stored CSV does not carry it; runs generated after the column was added store it
directly.

## Runs

| Strategy | Symbol / tf | Bars | Range | Run id |
| --- | --- | ---: | --- | --- |
| TrendlineBreakTrendVol | XAUUSD 15min | 99,172 | 2022-05-04 → 2026-11-30 | `686ceb46660e` |
| EnsembleBestStrategy | USDJPY 15min | 99,137 | 2022-09-20 → 2026-12-01 | `d0a4f4265aec` |
| MomentumBreakoutV1 | EURUSD 15min | 99,137 | 2022-09-19 → 2026-12-01 | `1acfd4b5c5f1` |
| OptimizedUSDBest | USDJPY 15min | 99,137 | 2022-09-20 → 2026-12-01 | `e1aa3cfc9516` |
| ScalpingProV2 | EURUSD 15min | 99,137 | 2022-09-19 → 2026-12-01 | `c84e6d961653` |
| TrendFollowerDCA | BTCUSD 1hr | 40,044 | 2022-05-04 → 2026-12-01 | `aef08d5d7d1e` |

The FX files begin in September 2022; that is where the downloaded history
starts, not a chosen filter.

## Headline results

| Strategy | Regime | Trades | Net PnL | Profit factor |
| --- | --- | ---: | ---: | ---: |
| TrendlineBreakTrendVol | mt5 | 1,072 | −9,771.39 | 0.6031 |
| TrendlineBreakTrendVol | delta | 745 | −9,865.89 | 0.4264 |
| EnsembleBestStrategy | mt5 | 2,518 | −1,564.01 | 0.1686 |
| EnsembleBestStrategy | delta | 4,030 | −3,851.67 | 0.0126 |
| MomentumBreakoutV1 | mt5 | 872 | −9,988.96 | 0.5170 |
| MomentumBreakoutV1 | delta | 560 | −9,988.54 | 0.3102 |
| OptimizedUSDBest | mt5 | 7,828 | −4,928.94 | 0.1147 |
| OptimizedUSDBest | delta | 6,926 | −6,739.56 | 0.0125 |
| ScalpingProV2 | mt5 | 873 | −9,989.30 | 0.2746 |
| ScalpingProV2 | delta | 524 | −9,989.86 | 0.1015 |
| TrendFollowerDCA | mt5 | 1,213 | +1,148.94 | 1.0128 |
| TrendFollowerDCA | delta | 1,229 | −667.00 | 0.9924 |

Starting balance was $10,000 with risk-percent sizing at each bundle's own
`risk_percent`. These are simulation results, not a profitability claim.

USDJPY profit, spread and margin are booked in yen by the contract, so the
engine converts them to USD at the fill price (the same convention as the paper
broker). The archived USDJPY trades above were regenerated after that fix; do not
compare them with earlier snapshots.

## Reproduce one run

```bash
python3 -m strategies.TrendFollowerDCA.python.backtest \
  --csv data/mt5/history_2016_2026/BTCUSD/1hr.csv \
  --symbol BTCUSD --timeframe 1hr \
  --from 2022-05-04 --to 2026-12-01
```

Swap the module, CSV, symbol and timeframe for another row. The run is
deterministic: the same data, parameters and code produce the same `run_id` and
byte-identical trades CSVs.

## Columns

`trade_id, strategy_id, symbol, timeframe, regime, side, entry_time,
entry_price, entry_fill_price, exit_time, exit_price, exit_fill_price,
quantity, gross_pnl, spread_cost, slippage_cost, commission, funding, costs,
net_pnl, exit_reason, bars_held`

`net_pnl = gross_pnl - costs`, and `costs` is the sum of spread, slippage,
commission and funding. `exit_reason` is `STOP`, `TARGET`, or `END_OF_DATA`.
