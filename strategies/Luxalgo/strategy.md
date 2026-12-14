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

<!-- backtest-stats:start -->
## Backtest Stats

| Mode | Symbol | TF | Broker | Period | Trades | Win % | PF | Net P&L | Return % | Max DD % | Costs | Run ID | Trades CSV |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| simple | XAUTUSD | 15min | delta | 2026-04-17..2026-12-12 | 707 | 28.3% | 0.24 | $-9,995.77 | -99.96% | 99.96% | $10,803.77 | `a6773472af75` | `trades/luxalgo_xautusd_15min_simple.csv` |
<!-- backtest-stats:end -->
