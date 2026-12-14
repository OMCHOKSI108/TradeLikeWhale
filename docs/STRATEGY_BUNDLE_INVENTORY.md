# Strategy bundle inventory

This inventory separates the seven top-level named strategy directories from the
six active bundles and one draft bundle discoverable by the compatibility
registry. It is an explicit migration record, not a second runtime registry.

## Active registry bundles (6)

These bundles contain the preserved JSON contract and are discoverable through
`core.strategies.registry.names()`:

- `EnsembleBestStrategy`
- `MomentumBreakoutV1`
- `OptimizedUSDBest`
- `ScalpingProV2`
- `TrendFollowerDCA`
- `TrendlineBreakTrendVol`

Their v2 YAML metadata, Python runtime references, and compatibility artifact
status are validated by `backend/tests/unit/test_strategy_yaml_registry.py`.

Each bundle also exposes a runnable CSV backtest entry at
`strategies/<Name>/python/backtest.py`. The file fixes the bundle id and
defaults, then delegates to `backtester.simple.strategy_cli`; decision logic and
hyperparameters stay in the bundle's canonical implementation and
`default.json`. See `docs/SIMPLE_BACKTEST.md`.

## Draft registry bundle (1)

`Luxalgo` is a draft YAML/Python bundle created from the supplied Pine source.
It supports `XAUTUSD` and `PAXGUSD` on `5min` and `15min`, but all symbol
presets are disabled, live execution is false, and no backtest has been run.
MQL5 parity is `N/A` because no authoritative MQL5 source was supplied.

## Top-level strategy bundles (7)

The historical `LuxAlgoV1` artifact is not the draft `Luxalgo` bundle. Its preserved MQL5 source is archived under
`research/catalog/LuxAlgoV1.mq5`; it has no complete legacy JSON
preset contract or authoritative Python implementation and is therefore **legacy-only**
and **not activated** in the registry, worker, or backtest batch.

The archived Pine indicator remains under `research/catalog/LuxAlgoV1.pine`
for provenance only and does not imply that the artifact is executable.

The historical file remains untouched. It must not be promoted by aliasing it to
the Trendline runtime: that would silently change signal and execution behavior.
Promotion requires an authoritative source mapping, a versioned Python signal
implementation, explicit risk/order semantics, and parity evidence.

## Migration decision

The draft bundle preserves the supplied Pine logic without promoting it to live
execution or silently inventing MQL5 parity. The historical artifact remains a
documented compatibility asset rather than a live strategy.
