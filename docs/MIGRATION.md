# Migration record

Baseline: research commit `798a1948a2c98dc024bdef9e6a8f49d65d7aadab`.
The initial foundation commits were `bb7849b` and `926c69e`.

## Implemented changes

- Consolidated the frontend under `apps/frontend`; retired both Streamlit dashboard
  entry points. Their reusable research engines remain available through research jobs.
- Replaced `server/` and `trading_backend/` with one public API and separate workers.
- Removed duplicated core strategy/indicator implementations. Recorded original signal
  outputs before migration and kept all five preset configurations unchanged.
- Captured every original API route and added contract tests against the consolidated
  application. Mutation endpoints now return queued commands rather than executing in HTTP.
- Added explicit activation, paper replay, account leases, persisted command IDs, and
  gateway request journaling. API startup and strategy selection never activate trading.
- Added schema-backed strategy bundles, research job/report access, Docker services,
  Vercel configuration, deployment templates, and CI quality/security/build checks.
- Preserved original notebooks, historical datasets, reports, and book notes. Converted
  oversized research compatibility modules into verified notebook-generated exports.

## Deliberate corrections

Tests cover invalid reversal plans, unknown submissions, replay restoration, queue
idempotency, startup behavior, indicator warmup, signal thresholds, API authentication,
and deterministic ensemble/moving-average research reports.

The old research loader contained a syntax error. The moving-average research path
also had eager circular imports, invalid warmup/index handling, mismatched equity
Series/DataFrame arguments, and incomplete seed resetting. Those integration errors
were corrected without introducing a new trading signal algorithm.

A worker always restarts stopped. Selecting a strategy is configuration, not activation.
Per-symbol preset defaults now apply to their own symbol; dashboard edits do not clear
the selected strategy. Invalid reversal sizes are rejected before closing a position.

## Retained assumptions and limits

The live ensemble and historical ensemble simulator retain their distinct original
signal/simulation assumptions; they are not presented as identical implementations.
Historical analytics include legacy annualization and cost assumptions. Historical
report numbers are not expected future profits. Optional model training remains
research functionality and is not wired into automatic broker decisions.

LuxAlgo Trendlines with Breaks source was not found in the repository's searchable
source or notebook cells. No guessed implementation was added. Preserve and register
the exact original research, settings, provenance, and repainting behavior when available.

A tracked PEM and runtime database were removed from the tracked tree. A private local
SQLite backup is retained under ignored `data/legacy/` when available. Previously
published credentials require rotation by their owner; removing files does not erase
Git history. Legacy SQLite is not imported automatically into a trading deployment.

The final verification report distinguishes completed checks from checks blocked by
network access, Docker daemon permissions, optional runtimes, or unavailable hardware.
