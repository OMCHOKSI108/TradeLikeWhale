# Strategy bundle inventory

This inventory separates the seven top-level named strategy directories from the
six bundles currently discoverable by the compatibility registry. It is an
explicit migration record, not a second runtime registry.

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
status are validated by `tests/unit/test_strategy_yaml_registry.py`.

## Top-level strategy bundles (7)

The seventh directory is `LuxAlgoV1`. It contains the preserved
`TrendlineBreaks_EA.mq5` source, but it does not contain the complete legacy JSON
preset contract or an authoritative Python implementation. It is therefore
classified as **legacy-only** and **not activated** in the registry, worker, or
backtest batch.

Its preserved Pine and MQL5 references are now package-local at
`pinescript/strategy_v1.pine` and `mql5/strategy_v1.mq5`; they are compatibility
links only and do not imply that the bundle is executable.

The historical file remains untouched. It must not be promoted by aliasing it to
the Trendline runtime: that would silently change signal and execution behavior.
Promotion requires an authoritative source mapping, a versioned Python signal
implementation, explicit risk/order semantics, and parity evidence.

## Migration decision

This classification preserves the existing artifact while preventing an
unverified strategy from becoming executable. A future dedicated milestone may
either reconstruct `LuxAlgoV1` from authoritative sources or formally retire
the artifact after operator approval. Until then, it remains a documented
compatibility asset rather than a live or backtest strategy.
