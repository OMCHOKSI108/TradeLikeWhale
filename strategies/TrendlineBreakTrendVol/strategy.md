# TrendlineBreakTrendVol

Research-only strategy preset for XAUUSD. It wraps the simulation engine in
`strategies/TrendlineBreakTrendVol/python` and the archived LuxAlgo indicator in
`research/catalog/LuxAlgoV1.pine`; it is **not** wired to the trading worker and cannot
place orders.

## Signal

Pivot highs/lows confirmed after 14 bars, ATR-based slope, a decaying upper and
lower trendline, and a breakout on the `0 -> 1` transition only. One signal per
pivot, evaluated on the closed bar. Identical to the LuxAlgo indicator.

## Filters

- H4 EMA(50) with a 5-bar slope and close on the right side.
- ATR(14) / close >= 0.12% on the signal bar.
- No new entries Saturday/Sunday (UTC). An open trade is held, with its stop
  and target live, rather than flattened for the weekend.

## Execution

Next-bar-open entry, 1.5 x ATR(14) stop, RR target, breakeven at 1R, ATR
trailing from 1.5R, 1% risk sizing, one position at a time, $0.02 slippage and
no commission.

## Fitted parameters

| Knob | Best return (M15) | Lower risk (M30) |
| --- | --- | --- |
| Timeframe | 15min | 30min |
| RR | 5.0 | 3.5 |
| Trades (2023-2026) | 749 | 591 |
| Win rate | 33.0% | 35.2% |
| Profit factor | 1.24 | 1.32 |
| Return | +228.5% | +163.6% |
| Max drawdown | -21.2% | -14.4% |

Both are in-sample on one MT5 feed. The untouched 2022 slice is roughly flat, so
treat the numbers as a hypothesis to forward-test, not an edge. Full grids and
caveats: `docs/TRENDLINE_BACKTEST.md`.

## Files

- `default.json` — fitted configuration.
- `schema.json` — validation for edits.
- `python/strategy_v1.py` — shared Python signal implementation.

## Runtime

A closed candle produces a signal; risk and execution live outside the strategy.
Nothing in this folder activates live trading.

<!-- backtest-stats:start -->
## Backtest Stats

| Mode | Symbol | TF | Broker | Period | Trades | Win % | PF | Net P&L | Return % | Max DD % | Costs | Run ID | Trades CSV |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| advanced | XAUUSD | 15min | delta | 2024-01-02..2026-11-30 | 1095 | 9.3% | 0.23 | $-8,702.34 | -24.86% | 58.76% | $8,828.90 | `e717715e11f3` | `trades/trendlinebreaktrendvol_xauusd_15min_advanced.csv` |
<!-- backtest-stats:end -->
