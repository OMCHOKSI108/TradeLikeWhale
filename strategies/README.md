# Strategy registry and provenance

Each of the five original presets has `strategy.md`, `default.json`, `schema.json`,
`implementation.py`, and `changelog.md`. Defaults are immutable deployment artifacts;
validated operator overrides are persisted in SQL. Adapters reference one authoritative
ensemble implementation in `core/strategies/ensemble/implementation.py`.

Preset names such as Scalping, Momentum, or DCA describe original configuration intent.
They do not establish independent algorithms. No averaging or discretionary entry logic
was invented during this migration. All 128 recorded ensemble signal cases are checked
against the original pre-migration outputs.

The two historical backtesting engines remain separate because their signal, sizing,
and execution assumptions differ. Research results are historical, not guarantees.

## Experimental notebook catalog

The original experiment collection is preserved under `research/notebooks/experiments`:

- Genetic programming and saved-model inference.
- PPO reinforcement-learning experiments.
- Ichimoku trend and MACD/EMA trend variants.
- Flag/triangle patterns and breakout/liquidity-sweep experiments.
- Multi-timeframe session breakouts.
- Low-volatility portfolios and ETF/momentum-volatility experiments.
- NIFTY big-move experiments.
- XGBoost indicator classification, transformer experiments, and news sentiment.
- Terminal connection and educational algorithm snippets.

These notebooks are not automatically registered as broker-executable strategies.
Promoting one requires extracting its exact signal logic, defining a schema and defaults,
recording provenance, and validating it through the same worker/risk/execution contracts.
Saved pickle/dill model files are trusted-local research artifacts and are never loaded
by the API or trading worker.

LuxAlgo Trendlines with Breaks is implemented as a research strategy, not a live
preset: the archived Pine indicator is under `research/catalog/LuxAlgoV1/pinescript/`,
the fitted Pine strategy is `strategies/TrendlineBreakTrendVol/pinescript/strategy_v1.pine`,
the config package is
`strategies/TrendlineBreakTrendVol/`, and the authoritative engine is
`research/backtesting/trendline`. It has no worker registration or order path.
