# EnsembleBestStrategy

Best performing ensemble strategy based on comprehensive backtesting results. Total profit: $77,256.74 across all symbols with 52.8% win rate.

## Implementation

This is a configuration preset of the preserved EnsembleStrategy, not a new algorithm.
ADX below the configured threshold returns HOLD. EMA trend, RSI, stochastic, MACD,
Bollinger-band, momentum, and volume signals contribute weighted votes. A score
strictly above signal_threshold buys; strictly below its negative sells.
Optional LSTM/RL inputs are supported by the signal interface but are not wired into
the production worker. Defaults are preserved byte-for-value from the original JSON.

## Runtime

A closed candle generates a signal; risk and execution live outside this strategy.
ATR multiples set stop and target distances. The default execution policy preserves
fixed lot sizing. A worker restart requires explicit activation.

## Historical configuration notes

The original combined_logic and risk_management descriptions remain in default.json.
Descriptions such as DCA do not establish implemented averaging behavior; no DCA
orders are introduced by this migration. Historical performance values are research
metadata and are never guarantees. Per-symbol defaults are overridden only by
explicit dashboard configuration.
