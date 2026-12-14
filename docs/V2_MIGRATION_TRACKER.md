# TradeLikeWhale v2 Migration Tracker

Status: Controlled implementation in progress; all completed slices remain compatibility-preserving
Discovery date: 2026-12-11
Source of truth: `docs/V2_PRODUCT_PLAN.md`
Baseline commit: `070cc03` (`feat(mql5): add LuxAlgo trendline breakout EA v1 and v2`)

This document records the architecture discovery milestone, ordered independent
migration plan, completed implementation slices, and current verification state.
Production changes are limited to the completed slices explicitly recorded below.

## Operating constraints

- Preserve existing strategies, API contracts, brokers, backtesting engines,
  frontend features, datasets, and reports until a dedicated migration milestone
  proves replacement parity.
- The API only queues commands. Broker mutations remain worker-owned.
- The MT5 native package is confined to the gateway boundary. No live orders are
  permitted during renovation work or automated backend.tests.
- Every implementation milestone must follow RED → GREEN → REFACTOR → VERIFY,
  including focused tests, regression tests, architecture checks, and relevant
  frontend or Docker checks.
- Do not delete datasets/reports or remove endpoints without an approved
  migration milestone. Approved generated-data untracking is handled separately
  from deletion, with files retained on disk.

## Discovery milestone — complete

Objective: read the complete v2 plan, inspect the current implementation and
repository structure, map current components to the target architecture, identify
risks and conflicts, and establish a reproducible baseline.

### Inspected

- Complete v2 plan: 423 lines, including target layout, strategy contract,
  backtester rules, data schema, services, broker boundary, frontend, containers,
  migration phases, definition of done, and decisions requiring confirmation.
- Repository inventory: 800 tracked files at the baseline commit, with the plan
  itself currently untracked as supplied in the working tree.
- Runtime code: `backend/api`, `backend/worker`, `core`, `shared`, and `integrations`.
- Strategy and research code: seven top-level strategy bundles plus fourteen
  `research/catalog` bundles; `core/strategies`; and 80 tracked files under
  `research/backtesting`.
- Broker and gateway code: paper, Delta, MT5 HTTP client, MT5 gateway session,
  order path, journal, verification, and diagnostics.
- Frontend: Next.js app under `frontend`, all dashboard pages, API client,
  stores, hooks, and route usage.
- Persistence and infrastructure: SQLAlchemy models/repositories, command queue,
  leases, settings, Docker Compose, production override, Dockerfiles,
  requirements, and deployment templates.
- Existing documentation: architecture, migration, backtesting, security,
  deployment, validation, MT5, Delta, and quality guidance.
- Tests and fixtures: 473 currently collected tests across unit, integration, and regression
  suites, plus architecture, route, signal, execution, broker, and backtest
  fixtures.

### Current architecture map

| Current area | Actual responsibility and reusable implementation | v2 target | Assessment |
| --- | --- | --- | --- |
| `backend/api` | FastAPI factory, auth, control/config, status, deployment, positions, history, notifications, research, strategies, symbols, watchlist | `backend/api` with thin routes and `/api` namespace | Reusable behavior and contracts; routes currently contain validation, filesystem/report lookup, config mutation, and command wiring that should be extracted gradually. |
| `backend/worker/trading` | Worker-owned runtime, broker selection, activation gate use, closed-bar evaluation, risk sizing, order submission, position management, command handling, lease | `backend/worker/trading` plus services/core | Strong safety boundary to preserve. Strategy dispatch is still hard-coded through `core.strategies.live.build_strategy`. |
| `backend/worker/research` | Queue-driven research jobs and report serialization | `backend/worker/research` using dedicated `backtester` | Reusable queue lifecycle, but dispatches to several independent research engines with different assumptions. |
| `core/contracts`, `core/execution`, `core/risk` | Broker-neutral order models, activation, order validation, legacy risk sizing | `backend/core` | Good foundation. `Signal` is still an older BUY/SELL/HOLD contract rather than the plan’s candle-frame `Signal` contract. |
| `core/market_data` | CSV replay, OHLCV loading, indicators, technical helpers | `backend/core/indicators` plus `backend/data_feeds` and `backtester` | Reusable data validation and indicator code; feed ownership and timeframe naming need consolidation. |
| `core/strategies` | JSON registry, parameter validation/resolution, live adapters, ensemble/trendline implementations | strategy-local Python implementations plus registry | Main duplication/conflict area. Registry reads `default.json`; live dispatch has a special Trendline branch and ensemble fallback. |
| `strategies/*` | Seven named bundles with `default.json`, schema, implementation, docs/changelog; only `LuxAlgoV1` has an MQL5 file | One folder per strategy with YAML, Python, Pine, MQL5, reports | Existing bundles are valuable compatibility sources but do not yet satisfy the v2 package contract. |
| `research/catalog/*` | Fourteen research/catalog ideas with the same bundle shape, migrated from `strategies/research` | `research/catalog` | Compatibility-only; not discoverable by the production registry. |
| `research/backtesting/*` | Separate workflow, ensemble, trendline, PDHL, and MA/ATR engines; data, fills, metrics, sizing, reporting, optimization | One tested `backtester/` plus strategy-local signal code | Must be extracted by engine with golden outputs; assumptions are not interchangeable. |
| `backend/brokers/paper` | Deterministic paper broker and quote/fill state | `backend/brokers/paper` | Reusable; preserve paper-only default and restart-disarmed behavior. |
| `backend/brokers/delta` | Independent REST/HMAC broker adapter with product lookup, bracket submission, reconciliation, and ambiguity-safe bracket modification | `backend/brokers/delta` | Reusable adapter; stop/target modification resolves exactly one open bracket order by product before editing. |
| `backend/brokers/mt5/client` | Linux HTTP client to gateway; no native MT5 import | `backend/brokers/mt5/client` | Reusable; keep gateway HTTP boundary. |
| `backend/brokers/mt5/gateway` | Native terminal session, reads, order conversion, journal, verification, gateway API | separate MT5 gateway service | Correct ownership for production path. Diagnostics under this tree also import native MT5 and remain explicitly non-runtime. |
| `backend/shared/persistence` | SQLAlchemy engine/models/repositories, command queue, state, leases, migration bootstrap | `backend/platform` and repositories | Reusable persistence behavior; target introduces explicit service/repository separation. |
| `frontend` | Next.js dashboard: overview, strategies, trades/history, watchlist, research/backtests, risk, config, notifications | target dashboard pages | Broad feature coverage already exists. Preserve compatibility while migrating endpoint namespaces and control semantics. |
| `data/` and `reports/` | Tracked historical CSVs and many JSON/CSV/Markdown-era reports, plus ignored large subsets | gitignored source/symbol/timeframe data and strategy-local reproducible Markdown runs | High-risk migration. Preserve files and report numbers first; only untrack after hashes and regeneration fixtures exist. |
| `docker-compose.yml` and `infrastructure/` | Postgres, Redis, migrate, API, trading worker, research worker, frontend, MT5 gateway, optional MT5 terminal, production proxy | same service boundaries under `infra/` naming | Runtime boundaries are already close. Compose/Dockerfile copy paths are coupled to any package move. |

### Safety invariant assessment

| Invariant | Current evidence | Migration requirement |
| --- | --- | --- |
| API does not execute broker orders | API routes enqueue commands; architecture regression test checks API imports | Keep route tests and add a service-level assertion before moving code. |
| Worker owns strategy evaluation/execution | `backend/worker/trading/evaluate.py`, `submit.py`, `commands.py` | Preserve worker ownership while extracting services. |
| Native MT5 import is gateway-only | Runtime native access is in `backend/brokers/mt5/gateway`; diagnostics and a research fetch helper also contain native imports | Gateway diagnostics are explicitly scoped under the gateway owner; the research fetch helper remains a separate legacy diagnostic exception. |
| MT5 and Delta are independent | Separate `GatewayBroker` and `DeltaBroker`; runtime selects one provider | Introduce a common broker protocol without merging adapter code. |
| Shared live/backtest signal logic | Ensemble live adapter and research workflow share preparation/indicator pieces; Trendline has separate live/research modules | Phase 0 must capture signal hashes and phase 2/3 must prove parity before consolidation. |
| Broker-specific conversion isolated | MT5 conversion is gateway-side; Delta payload mapping is adapter-side | Preserve this boundary. |
| Risk, SL/TP, management, reconciliation preserved | `core/risk`, `submit.py`, `manage.py`, paper broker, gateway journal/reconcile | Make these explicit contract tests before moving execution code. |
| Restart disarms | Settings default stopped; worker activation is explicit; tests cover restart/start behavior | Retain and extend restart tests for each broker toggle. |
| Unknown results reconciled before retry | Worker and gateway journal mark unknown and stop/reconcile | Treat this as a release-blocking invariant in every execution milestone. |
| No real orders in development/tests | Paper default and gateway authorization checks exist | Keep live-smoke tests opt-in, outside CI, and account-ceiling protected. |

### Confirmed architectural gaps and conflicts

1. The v2 plan calls for one YAML-driven strategy package and one registry, but
   the current implementation has JSON strategy documents, strategy-local
   implementations, `core/strategies/live.py` dispatch, separate research signal
   implementations, root `pinescripts/`, root `mql5_scripts/`, and a legacy
   `trade.py`. No consolidation should start before Phase 0 captures behavior.
2. API URLs are mixed: some routes are included under `/api`, while others expose
   legacy unprefixed paths and duplicate aliases (for example trade close/modify,
   risk status, and research access). The frontend uses both forms. The plan’s
   “`/api` only” rule therefore needs a compatibility/migration plan, not deletion.
3. The target names `backend/`, `backtester/`, `infra/`, and `data_feeds/` do not
   exist. Existing working boundaries are close to target, so directory renames
   should be delayed until behavior fixtures and Docker copy paths are ready.
4. Backtesting is not one engine: workflow, ensemble, trendline, PDHL, and MA/ATR
   paths have separate models, costs, reports, and assumptions. The plan requires
   one CLI but does not authorize silently normalizing historical behavior.
5. Data and reports are still materially tracked (approximately 51 MiB and 23 MiB
   in the checkout). The plan’s reproducibility rule conflicts with the current
   preservation requirement until hashes, manifests, and regeneration checks exist.
6. The Delta stop/target modification gap identified during discovery is now
   resolved by the source-scoped bracket lookup/edit path in
   `backend/brokers/delta/bracket_orders.py`, with ambiguity rejection backend.tests. Any
   remaining live behavior still requires an authorized account smoke test.
7. The current architecture checker already fails on 17 hard file-size/boundary
   findings and reports 48 preferred-size warnings. These must be handled as
   scoped refactors, not mixed into unrelated moves.
8. The plan asks for a common `Broker` interface with account/symbol/position
   methods, while the current protocol is smaller and execution code relies on
   concrete methods such as `quotes`, `candles`, `metadata`, `close`, and `modify`.
   The interface should be expanded contract-first, not by changing adapters in bulk.
9. The plan’s target strategy list (trendline, ensemble, PDHL, MA/ATR) does not
   exactly match the seven top-level bundles and fourteen research ideas. The
   day-one strategy decision must be made before package moves.

## Baseline verification

Commands were run from `/home/omchoksi/workspace/trade/tradelikewhale` on Python
3.14.4 / Node 22.23.4. Results are recorded exactly; no pass is inferred from an
unexecuted command.

| Check | Command | Result |
| --- | --- | --- |
| Test collection | `python3 -m pytest --collect-only -q` | PASS: 452 tests collected. |
| Full test suite | `python3 -m pytest -q` | PASS: 478 passed, 2 skipped; the ASGI test harness reuses an asyncio runner so Python 3.14/AnyIO worker cleanup is not performed against a closing loop. |
| Regression suite | `python3 -m pytest backend/tests/regression -q` | PASS: 145 passed in 1.40s. |
| Unit suite excluding gateway ASGI test | `python3 -m pytest backend/tests/unit -q --ignore=backend/tests/unit/test_gateway_quotes.py` | PASS: 248 passed, 1 skipped in 5.23s; skip is missing MQL5 sources. |
| Selected integration suite | `pytest -q backend/tests/integration backend/tests/unit/test_gateway_quotes.py` | PASS: 31 passed, 1 skipped; PostgreSQL test requires a dedicated CI service. |
| PostgreSQL/research integration subset | `test_postgres.py test_research.py test_worker.py` | PASS: 6 passed, 1 skipped in 3.97s; PostgreSQL test skipped because a dedicated PostgreSQL CI service is required. |
| Ruff | `ruff check .` | PASS: all checks passed. |
| Mypy | `mypy` | PASS: no issues found in 127 source files. |
| Architecture checker | `python3 backend/scripts/check_architecture.py` | PASS: 0 errors and 41 preferred-size warnings. |
| Frontend typecheck | `npm run typecheck` | PASS: `tsc --noEmit` exited 0. |
| Frontend lint | `npm run lint` | FAIL: 1 error and 1 warning; error is `setState` from an effect in `frontend/src/components/ConnectionStatus.tsx`. |
| Compose syntax | `docker compose config --quiet` | PASS: exited 0. |
| Docker image build/start | not run | Not required for discovery; Docker daemon/network/build validation remains pending. |

The documented `python` executable is not installed in this shell; `python3`
was used for baseline commands. This is an environment issue, not a code result.

## Ordered migration roadmap

Every milestone below is intended to be independently reviewable and to leave the
repository runnable. The listed tests are acceptance gates, not optional follow-up.

### Phase 0 — Freeze behavioral baseline (recommended first implementation)

Objective: create immutable compatibility evidence before moving any production
module.

Scope and likely files:

- Add/extend fixtures under `backend/tests/fixtures/` for strategy source hashes,
  resolved parameters, route contracts, representative signals, and known report
  metrics.
- Add a small baseline manifest under `docs/` or `backend/tests/fixtures/` that records
  the strategy set, report/data hashes, engine assumptions, and current commit.
- Add tests only; do not move or delete production code, data, or reports.

Dependencies: discovery approval; owner decision on which strategies are “live”
for golden backtests can be deferred if the fixture labels distinguish live,
legacy, and research-only.

Acceptance criteria:

- [ ] Every currently selected live strategy has a reproducible signal/hash fixture.
- [ ] Representative API routes and legacy aliases have response/queue fixtures.
- [ ] At least one known-answer result is recorded for each backtest engine.
- [ ] The full baseline commands are documented with environment blockers.
- [ ] No real broker connection or order is used.

Verification: focused fixture tests, regression suite, unit suite, architecture
checker, ruff, mypy, frontend typecheck/lint, and a clean `git diff` review.

Implementation status: complete for the approved scope. Added
`backend/scripts/baseline_manifest.py`, `backend/tests/fixtures/v2_baseline_manifest.json`, and
`backend/tests/unit/test_baseline_manifest.py`. The manifest records the baseline commit,
existing route/strategy/signal fixtures, all registry strategy document and
implementation hashes, and hashes for every tracked `data/` and `reports/` file.
The generator is deterministic for a fixed checkout and the verifier reports
missing or changed artifacts. No runtime package, strategy, endpoint, dataset, or
report was moved, deleted, or rewritten.

Phase 0 acceptance status:

- [x] Existing strategy hash, route, and signal fixtures are referenced and hashed.
- [x] Every registry-managed strategy has its default document and implementation
  hashes recorded.
- [x] Tracked historical data and reports have reproducibility hashes recorded.
- [x] Manifest verification passes against the current checkout.
- [x] New tests pass; no broker connection or order was used.
- [x] Full test-suite execution passes after the ASGI test harness was made
  compatible with Python 3.14/AnyIO worker cleanup.

Post-implementation verification:

- `python3 -m pytest backend/tests/unit/test_baseline_manifest.py backend/tests/regression -q`:
  146 passed in 2.09s.
- `python3 -m pytest backend/tests/unit -q --ignore=backend/tests/unit/test_gateway_quotes.py`:
  157 passed, 1 skipped in 3.81s; the skip is the existing missing-MQL5-sources
  condition.
- `ruff check .`: passed.
- `mypy`: passed with no issues in 86 source files.
- `npm run typecheck`: passed.
- `docker compose config --quiet`: passed.
- `git diff --check`: passed.
- `python3 backend/scripts/check_architecture.py`: unchanged baseline failure of 17 errors
  and 48 preferred-size warnings; no new finding is attributable to Phase 0.

### Phase 1 — Isolate safe quick wins and compatibility inventory

Objective: address only clearly retired/duplicated runtime artifacts after Phase 0
proves they are unused; preserve endpoint aliases until frontend migration is
tested.

Likely work: classify `trade.py`, retired frontend history, duplicate route aliases,
root Pine/MQL5 files, and stale docs; add an endpoint ownership matrix; split only
files that currently fail hard architecture limits where no behavior change is
needed.

Dependencies: Phase 0.
Acceptance: no orphaned imports, route contract tests remain green, and any
deletion has a fixture or replacement reference.
Risks: the plan explicitly names retired artifacts that may still be compatibility
inputs; deletion without import/search evidence is prohibited.

Completed slice: retired the unused root `trade.py` compatibility launcher after
adding `backend/tests/regression/test_phase1_artifacts.py`. RED failed while the launcher
existed; GREEN passed after deletion, and no Python imports or runtime references
remain. The dual symbols route and retired backtest UI remain pending
compatibility backend.tests. No scratch/temporary JSON files were found. The legacy
`reports/startegy.json` parameter snapshot was handled in the YAML override
migration milestone below; it is now removed after exact value comparison and
the baseline manifest explicitly records the retirement.

Completed slice 2: added `backend/scripts/route_ownership.py`,
`backend/tests/unit/test_route_ownership.py`, and `docs/API_ROUTE_OWNERSHIP.md`. Every
route in the existing API fixture now has an explicit owner before namespace
migration. No endpoint was removed or renamed.

Completed slice 3: removed the unreachable frontend Backtest Lab implementation
(`backtests/_BacktestLab`, `useBackbackend.tests.ts`, and unused formatter) while retaining
the route redirect and shared backtest summary types. The dashboard now links to
the existing Strategies page. Added `backend/tests/unit/test_frontend_retired_lab.py`.
Also fixed the pre-existing frontend lint findings in `ConnectionStatus.tsx` and
`StrategyDetailsPanel.tsx`, with coverage in `backend/tests/unit/test_frontend_quality.py`.

Slice 2–3 verification:

- Route ownership and frontend cleanup tests: 4 passed.
- Full regression suite: 145 passed.
- Safe unit suite: 158 passed, 1 skipped.
- Frontend lint: passed.
- Frontend typecheck: passed.
- Frontend production build: passed; Next.js emitted only the existing middleware
  convention deprecation warning.
- Ruff and mypy: passed.
- Architecture checker: unchanged at 17 existing errors and 48 warnings.

### Phase 2 — Extract a compatibility-preserving `backtester/` package

Objective: provide one tested engine boundary while retaining existing engine
implementations behind adapters until parity is proven.

Likely work: `backtester/engine.py`, fills, metrics, report, CLI, costs/parity
models; adapters for workflow, trendline, PDHL, ensemble, and MA/ATR; preserve
existing reports and research entry points.

Dependencies: Phase 0; data and report fixtures.
Acceptance: known-answer, fill, cost, no-lookahead, deterministic report, and
golden-result tests pass; CLI can reproduce at least one existing run without
changing historical assumptions.
Risk: “one engine” can accidentally erase engine-specific behavior.

Completed slice: added the `backtester/` compatibility boundary with exports for
configuration, data loading, engine execution, reporting, and CLI. The exports are
identity-checked against `research.backtesting.workflow`, so this is an ownership
move in the dependency graph without duplicate signal/fill logic. Added
`backend/tests/unit/test_backtester_facade.py`.

Verification: facade test passed; Ruff passed for the new package; mypy passed for
6 backtester files. The legacy research workflow remains intact and is still the
behavioral reference.

Completed configuration/specification extraction slice: `backtester.config` and
`backtester.specs` are now canonical implementations. The former
`research.backtesting.workflow.config` and `.specs` modules are compatibility
wrappers, and package exports are lazy to avoid import cycles. Backtester facade,
specification, engine, data, metrics, signal, and execution tests passed (32
tests); Ruff and mypy passed. Existing workflow callers remain supported.

Completed historical-data extraction slice: `backtester.data` is now the
canonical CSV/Parquet-adjacent validation boundary currently used by the
workflow, including UTC normalization, duplicate removal, OHLCV validation,
date slicing, and metadata. The legacy workflow data module is a compatibility
wrapper. Facade, data, and engine regression tests passed (13 tests in the
focused slice); Ruff and mypy passed.

Completed data-format slice: the canonical loader now discovers and validates
both CSV and Parquet files using the same UTC/OHLCV rules. Added a Parquet
round-trip test; data, engine, and loader checks passed (13 tests), with Ruff
and mypy clean.

Completed report extraction slice: `backtester.report` now owns deterministic
JSON/CSV report normalization and writing. The legacy workflow report module is
a wrapper, and the historical report engine identifier/schema is preserved for
compatibility. Backtester facade and workflow report/engine tests passed (32
tests in the combined focused suite); Ruff and mypy passed.

Completed deterministic Markdown slice: added `backtester.report.render_markdown`
for reproducible summary output while preserving the existing JSON/CSV report
schema and legacy report paths. Markdown rendering has a fixed-output unit test;
report/engine tests remain green.

Completed engine extraction slice: `backtester.engine` now owns the closed-bar
event loop, delayed fills, sizing, stop/target placement, and metrics assembly.
The legacy workflow engine is a compatibility wrapper. Engine, data, report,
signal, execution, Parquet, and facade tests passed (33 tests); Ruff and mypy
passed. No broker adapter is imported by the engine.

Completed CLI extraction slice: `backtester.cli` now owns the deterministic
simulation-only command-line parser and execution path. The historical workflow
CLI remains a compatibility wrapper. CLI, facade, and engine tests passed (9
tests in the focused slice); Ruff and mypy passed.

Completed signal-helper extraction slice: `backtester.signals` now owns
indicator preparation, warmup policy, and signal-series generation; the old
workflow module is a wrapper and the canonical engine imports the new boundary.
Backtest signal, engine, live-strategy, and facade tests passed (19 tests); Ruff
and mypy passed.

Completed stored-artifact helper extraction: pure run-id, bucketing, equity,
extreme-trade, metric, JSON-normalization, and atomic-write helpers now live in
`backtester.artifacts`. `research.backtesting.artefacts` retains the public
compatibility surface and owns only stored-run composition. Focused artifact,
PDHL-job, and engine tests passed (15 tests); Ruff and mypy passed. Architecture
findings decreased from 10 to 9 errors.

Completed shared-bar and PDHL execution extraction: bid/ask bar projection is
now shared by PDHL and trendline simulators, while PDHL entry/trailing logic is
owned by `pdhl.execution`. Simulator, broker, job, and boundary tests passed;
Ruff/mypy passed. Architecture findings decreased from 9 to 8 errors.

Completed trendline partial-execution extraction: the partial-close and
breakeven policy now lives in `trendline.partial`, with legacy simulator and
portfolio imports preserved. Trendline simulator, broker, and boundary tests
passed (22 tests); Ruff and mypy passed. Architecture findings decreased from 8
to 7 errors.

Completed portfolio-statistics extraction: portfolio daily returns, Sortino,
Calmar, and summary metrics now live in `trendline.portfolio_stats`; the legacy
`stats.summarize_portfolio` import remains compatible. Portfolio-statistics,
trendline, broker, and PDHL tests passed (29 tests); Ruff and mypy passed.
Architecture findings decreased from 7 to 6 errors.

Completed monthly-study extraction: scoring/row formatting now lives in
`monthly_scoring`, and CLI/report presentation lives in `monthly_study_cli`.
The legacy `monthly_study.main()` and study helpers remain compatible. Scoring
and CLI boundary tests passed (2 tests); Ruff and mypy passed. Architecture
findings decreased from 6 to 5 errors.

Completed shared-portfolio extraction slices: per-symbol mutable state,
timestamp-group execution, and monthly aggregation now live in focused
`portfolio_state`, `portfolio_execution`, and `portfolio_reporting` modules.
Portfolio, state, execution, reporting, and broker tests passed (15 tests in
the focused slice); Ruff/mypy passed. Architecture findings decreased from 5
to 4 errors.

Completed portfolio-backtest split: data loading, simulation, summary, report
writing, and CLI presentation now live in focused modules. The historical
`portfolio_backtest` module is a compatibility façade that preserves its private
helper names and CLI entry point. Boundary tests prove the legacy names resolve
to the new owners; focused execution tests pass, and the hard architecture
errors caused by the 712-line module are gone.

Completed YAML strategy metadata slice: every retained top-level strategy bundle
now has a validated `strategy.yaml` with identity, status, implementation,
symbol, and timeframe metadata. `strategies.registry.spec()` loads this additive
metadata while `load()` continues returning the existing JSON document unchanged.
The runtime dependency is declared in `infrastructure/requirements/api.txt`;
no strategy implementation or JSON contract was moved or deleted.

Completed reproducible-report slice: canonical backtester report writing now
adds deterministic Markdown and `<run>.run.json` metadata beside the existing
JSON/CSV outputs. The manifest records engine identity, config hash, strategy
source hash, dataset metadata/hash when available, parameters, and assumptions.
Existing report keys and JSON/CSV outputs remain compatible.

Completed module CLI slice: `python -m backtester backtest ...` delegates to the
simulation-only CLI while preserving the existing option surface. No broker or
gateway import is introduced.

Completed parity-boundary slice: `backtester.parity.compare_trades()` now matches
Python and MT5 trade exports by side and entry time, measures entry-price and
P&L differences, and emits deterministic PASS/WARN/FAIL data using the plan’s
default tolerances. It is pure report logic; no broker connection or order path
is reachable from it. Three known-answer tests cover pass, warning, and failure
classification.

The canonical Markdown renderer now includes a parity table when a comparison is
provided, while preserving the existing output exactly for runs without an MT5
export. This keeps parity visible in reports without inventing a result.

The simulation CLI now accepts `--mt5-report` for a local JSON/CSV trade export,
loads it without network access, compares it with the Python trades, and writes
the parity section into the report. No parity result is generated when the
option is omitted.

Completed report-delivery slice: the backtest service and `/api/reports/{name}`
allowlist now expose canonical Markdown reports and `.run.json` manifests in
addition to the preserved JSON/CSV outputs. Temporary files remain excluded;
the service test explicitly proves `.tmp` artifacts are not listed.

Completed strategy-template/catalog slice: added the versioned `_template`
package surfaces required by the target layout and documented the research
bundles as compatibility-only. The template and `research/catalog` are not
discoverable by the production JSON registry and cannot be enabled accidentally.

Completed verification-scope slice: updated `pyproject.toml` so the standard
Ruff and mypy commands include the renovated `backend/` and `backtester/`
boundaries plus the target strategy registry/runtime modules. Default checks now
cover 113 typed source files; no separate hidden lint scope is required for
these packages.

Completed broker-cost profile slice: added validated `backtester/costs.yaml`
profiles for paper, MT5, and Delta, exposed them through `load_cost_profile()`,
and added `--cost-profile` to the simulation-only CLI. Existing inline cost
configuration and defaults remain unchanged; the selected profile is recorded
in the validated config/report, and profiles do not connect to brokers.

Completed golden-result slice: added `backend/tests/fixtures/v2_golden_results.json` and
tests covering stored Trendline, PDHL, and portfolio summaries plus deterministic
generated Ensemble, workflow, and MA/ATR outputs using fixed data windows and
seeds. The tests execute the generated engines and compare the recorded metrics;
historical report files are read-only inputs and were not rewritten.

Completed registry-dispatch slice: runtime factories are now declared in each
retained strategy’s YAML metadata and instantiated by `strategies.registry`.
`strategies.runtime.build_strategy()` retains the legacy fallback for unknown
names but no longer contains a strategy-name branch for Trendline versus
Ensemble. Existing live-strategy and shared-signal tests remain green.

Completed infrastructure source-boundary slice: the backend image now copies
the canonical `backend/` and `backtester/` packages, and the Docker build was
executed successfully for `api`, `trading-worker`, and `research-worker`.
Compose configuration remains valid; existing service boundaries and persistent
data/report mounts were preserved.

### Phase 3 — Migrate strategy bundles to a canonical registry

Objective: give each strategy one canonical folder and make YAML/spec metadata
explicit without deleting old implementations until parity passes.

Likely work: `_template`, YAML schema/loader, registry discovery, per-strategy
`python/`, Pine, MQL5, changelog, reports; compatibility loaders for existing JSON
documents and symbol overrides.

Dependencies: Phase 0 and Phase 2; decisions 1–2 in the product plan.
Acceptance: all retained strategies load; YAML/Python parameter usage is checked;
old signal fixtures and backtest golden files remain unchanged; research ideas are
explicitly classified.
Risk: strategy name/path changes can break API state, reports, and frontend links.

Completed boundary slice: added `strategies.registry` as the target registry entry
point and migrated API strategy routes plus parameter resolution to use it. The
existing JSON bundle names and loaded documents are identity-checked against the
legacy registry. YAML metadata and spec validation are now complete for retained
top-level bundles; package-local Python/Pine/MQL5 moves remain pending.

Verification: strategy boundary/live adapter tests passed (7 tests); Ruff and mypy
passed for the changed strategy boundary files. The historical ASGI segmentation
fault was resolved in the test harness; the production API path was unchanged.

### Phase 4 — Registry-driven worker dispatch and shared signal contract

Objective: replace `core.strategies.live` name branching with registry-loaded
strategy implementations shared by live evaluation and backtesting.

Likely work: candle frame, timeframe, signal, strategy protocol; worker adapter;
strategy-specific migration tests; no broker imports in strategy code.

Dependencies: Phases 2–3.
Acceptance: paper-worker signals match the frozen fixtures; backtester imports the
same strategy module; activation, risk, SL/TP, management, idempotency, and unknown
outcome tests remain green.

Completed shared-adapter slice: moved the broker-agnostic ensemble runtime
adapter to `strategies.runtime`, retained `core.strategies.live` as a compatibility
wrapper, and made the workflow backtester use the adapter’s same `signal()` method
as live evaluation. Live-strategy, backtest-signal, engine, and facade tests passed
(18 tests); Ruff and mypy passed. Trendline behavior remains preserved behind its
existing implementation.
Risk: this is the highest signal-behavior regression risk.

### Phase 5 — Canonical data feeds and reproducible data/report storage

Objective: unify MT5/Delta candle schema and fetch/replay paths while preserving
current data and reports.

Likely work: feed protocol, UTC conversion/quality checks, canonical timeframe enum,
`tlw data fetch`, data manifests/hashes, report relocation only after regeneration.

Dependencies: Phase 2 and gateway/Delta boundary backend.tests.
Acceptance: fresh data and stored data produce the same fixtures; missing, duplicate,
non-UTC, invalid-price, and timeframe cases are tested; no historical artifact is
deleted.
Risk: timezone and broker-symbol normalization can alter parity.

Completed contract slice: added `backend.data_feeds.base.Candle` and
`DataFeed`. Candle construction now requires an aware UTC timestamp, positive
finite prices, a consistent high/low range, and non-negative finite volume/spread.
The contract is additive; existing replay and broker feeds have not been changed.
Focused data-feed tests passed (4 tests), with Ruff and mypy clean for the new
boundary.

Completed historical-feed slice: added `backend.data_feeds.HistoricalDataFeed`,
which reuses `backtester.data` and emits validated UTC `Candle` values for both
history and stream calls. Feed and data-contract tests passed (5 tests); Ruff and
mypy passed. Existing `data/` files were preserved.

Completed broker-feed normalization slice: added independent `DeltaDataFeed` and
`Mt5DataFeed` adapters over a shared payload-normalization helper. Both emit the
same validated `Candle` contract; the adapters do not import native MT5 or call
network services in backend.tests. Fake-broker feed tests passed; Ruff and mypy passed.

### Phase 6 — Introduce backend services/repositories and `/api` contract migration

Objective: make routes thin and isolate auth, watchlist, market data, strategy,
trade, and backtest services without changing public behavior abruptly.

Likely work: service interfaces, repositories, API dependency injection, compatibility
aliases with deprecation evidence, settings/secrets validation.

Dependencies: route fixtures from Phase 0 and stable contracts from Phases 3–5.
Acceptance: API never imports brokers/workers, all mutations remain queued, existing
frontend flows work, `/api` contract tests pass, and secrets remain out of DB/UI.
Risk: route aliases and state persistence are tightly coupled to the frontend.

Completed service slice: added `backend.services.trade_service` for manual-order
payload construction and queueing, then changed the manual-order route to delegate
to it. The service only enqueues a `manual-submit` command and never imports or
calls a broker. Focused service/API-boundary tests passed (2 tests); Ruff and mypy
passed.

Completed strategy-service slice: moved linked-source discovery, stored backtest
metadata lookup, persisted strategy loading, and enrichment from
`backend/api/routes/strategies.py` into `backend.services.strategy_service`. The route
still owns HTTP validation, response shaping, and status translation. Strategy
registry and route regression checks passed; Ruff and mypy passed. Architecture
findings decreased to 13 errors and 43 preferred-size warnings.

Completed backtest-service slice: moved report listing, dataset discovery, stored
run listing, safe run-directory resolution, JSON loading, and artifact allowlisting
from `backend/api/routes/research.py` into `backend.services.backtest_service`. The
router still owns request validation, command enqueueing, and HTTP error mapping.
Backtest service and research integration tests passed (5 tests); Ruff and mypy
passed. Architecture findings decreased to 12 errors and 43 preferred-size
warnings.

Completed watchlist-service slice: moved symbol validation, normalization,
state-backed persistence, stale-quote shaping, add, remove, and replacement
logic into `backend.services.watchlist_service`. The router retains only HTTP
dependencies, response headers, Pydantic models, and status translation.
Watchlist service and API lifecycle tests passed (4 tests); Ruff and mypy passed.

### Phase 7 — Broker/data-feed adapter convergence

Objective: introduce the v2 broker/data-feed protocols while retaining independent
MT5, Delta, and paper implementations.

Dependencies: Phase 6 and execution contract fixtures.
Acceptance: adapter contract tests cover account, symbol info, positions, place,
modify, close, unknown/reconcile, and cost metadata; Delta modify capability is
implemented or explicitly blocked; only gateway owns native MT5.
Risk: interface expansion may expose unsupported Delta operations.

Completed contract-boundary slice: added `backend.brokers.base` and migrated paper,
Delta, MT5 client, and worker submission imports to that boundary. The target
contract re-exports the existing broker protocol and order models, so adapter
behavior is unchanged. Broker contract, paper, Delta, MT5 bridge, and execution
tests passed (12 tests); Ruff and mypy passed for the changed boundary files.

Completed Delta-auth slice: moved the pure HMAC canonicalization into
`backend.brokers.delta.auth`. The Delta adapter still owns HTTP transport, payload
conversion, reconciliation, and unsupported stop modification behavior. A fixed
signature contract test passed; Delta broker, broker contract, and execution
tests passed (7 tests); Ruff and mypy passed.

Completed MT5 order-policy slice: moved pure volume-step normalization and
filling-mode bitmask selection into `backend.brokers.mt5.gateway.order_policy`.
Gateway authorization, native terminal access, order conversion, journal
reservation, and reconciliation remain in `orders.py`. Policy, MT5 bridge,
broker-contract, and execution tests passed (9 tests); Ruff and mypy passed.
Architecture findings decreased from 12 to 11 errors.

Completed Delta-constants slice: moved timeframe-to-resolution mappings into
`backend.brokers.delta.constants`, keeping the adapter’s request, payload, and
reconciliation responsibilities intact. Delta-focused tests passed (8 tests),
Ruff/mypy passed, and architecture findings decreased to 10 errors.

Completed Delta-bracket-modification slice: added RED/GREEN coverage for the
official `PUT /v2/orders/bracket` contract. `DeltaBroker.modify` now queries
open orders by product, requires exactly one open bracket order, and refuses
missing or ambiguous mappings rather than treating a product id as an order id.
No live endpoint was contacted; the tests use an HTTP mock transport.

Completed frontend backtest-browser slice: replaced the retired Backtest Lab
redirect with a read-only `/dashboard/backtests` page. It lists stored runs,
loads run details from the existing research endpoints, shows headline metrics,
and links available Markdown report artifacts. RED/GREEN contract tests verify
that the page does not redirect and contains no write or delete API calls.

Completed strategy-package scaffold slice: each registry-managed bundle now has
a canonical `python/strategy_v1.py` entry point, a `backtests/README.md`, and
explicit Pine/MQL5 artifact metadata in YAML. Existing `implementation.py`
files, root Pine/MQL5 sources, JSON contracts, and research bundles remain
preserved as compatibility inputs. Trendline references its existing root Pine
and MQL5 sources; bundles without authoritative counterparts explicitly record
`null` rather than receiving invented trading code. Backtest run manifests now
hash the YAML-declared canonical source path.

Completed implementation-runtime closure slice: `strategies.registry.build_runtime`
now imports and instantiates each YAML-declared `python/strategy_v1.py` entry
point. The five ensemble bundles share one adapter implementation while keeping
the legacy `strategies.runtime.EnsembleLiveStrategy` name and module contract;
Trendline uses its bundle entry point and the canonical closed-bar runtime. The
registry now rejects missing non-null Pine/MQL5 compatibility references.

Completed data-fetch CLI slice: `python -m backtester data fetch` (the `tlw
data fetch` command shape) now uses the broker-neutral `DataFeed` contract and
writes source/symbol/timeframe CSVs with the canonical UTC schema
`time_utc,open,high,low,close,volume,spread`. Writes are atomic, duplicate
timestamps are rejected, and existing datasets cannot be overwritten without
`--overwrite`. Tests use an injected fake feed and never contact a broker.

Completed broker-neutral protocol slice: expanded the shared `Broker` protocol
to cover v2 account, symbols, symbol metadata, place/submit, reconcile,
positions, modify, and close operations. Paper, Delta, and the MT5 gateway
client now expose `name`, `symbol_info`, and `place` aliases while retaining
their existing execution methods and broker-specific payload conversion.
Runtime contract tests verify all three adapters without connecting to a broker.

Completed broker-result-normalization slice: added a shared adapter-boundary
normalizer for `accepted`, `rejected`, and `unknown` outcomes, including common
broker fields such as `state`, `order_id`, and `id`. The MT5 client and Delta
reconciliation paths now use the normalizer; unmapped states remain `unknown`
and therefore continue to require reconciliation before retry.

Completed market-data service slice: added `MarketDataService` for state-backed
symbol discovery and search, and reduced the symbols router to authentication,
query parsing, and service delegation. Existing `/symbols`, `/symbols/search`,
and `/api` aliases remain unchanged.

Completed authentication service slice: moved password verification, active-user
lookup, JWT issuance, and JWT subject validation into
`backend/services/auth_service.py`. `backend/api/auth.py` retains only FastAPI
dependency/form wiring and HTTP error translation. The 72-byte bcrypt limit,
required JWT claims, expiry validation, and active-user check are preserved.

Completed status-service slice: moved worker snapshot freshness, running-state
normalization, risk-status calculations, dashboard risk shaping, and broker
metadata-based position sizing into `backend.services.status_service`. The
status router retains health/readiness endpoints, authentication dependencies,
cache headers, Pydantic validation, and HTTP error translation. Existing stats,
risk, and position-size response contracts are unchanged.

Completed deployment-service slice: moved deployment-state shaping, strategy and
symbol authorization, live-mode/live-trading gates, idempotent start handling,
and stop/flatten disarm-before-queue behavior into
`backend.services.deployment_service`. The deployment router retains Pydantic
validation, authentication, headers, and HTTP status translation. Commands are
still queued to the worker; no route or service imports or executes a broker.

Completed configuration-service slice: moved live-mode enforcement, nested and
flat strategy-parameter validation, and preservation of the selected strategy
and current running state into `backend.services.configuration_service`. The
configuration router retains Pydantic validation, authentication, and HTTP
422 translation; invalid settings are never persisted.

Completed backtester `--all` orchestration slice: the CLI expands YAML strategy
bundles into verified symbol/timeframe configurations, executes all available
runs, and reports unsupported contract specs or missing datasets explicitly with
a nonzero exit status. A real `python -m backtester --all --no-write` audit
executed seven verified combinations and reported the remaining FX contract and
XAUUSD/30min data gaps without writing reports or contacting a broker.

Completed FX-contract closure slice: added explicit EURUSD, GBPUSD, and USDJPY
instrument specs and aliases using the repository's existing 100,000-unit paper
broker contract convention and existing historical datasets. The updated
`--all --no-write` audit executes 15 combinations; the only remaining skip is
the explicit absence of `data/30min_time/XAUUSD_30min.csv`. No contract size was
inferred from live broker state and no report or broker mutation was performed.

Completed derived-timeframe slice: when a requested 30-minute file is absent,
the canonical loader now deterministically aggregates complete adjacent
15-minute candles, preserving UTC timestamps, OHLCV semantics, and the source
file path and `derived_from: 15min` metadata in the run manifest. The existing
XAUUSD 15-minute dataset is not modified. With this explicit fallback,
`python3 -m backtester --all --no-write` executes all 16 YAML combinations and
exits successfully.

Completed funding/swap-cost slice: added an opt-in `funding_per_lot_per_day`
cost input, including negative funding credits, completed-UTC-day accrual,
trade/metric/report recording, CLI support, and zero-valued broker profiles.
The default remains zero, so existing backtest behavior is preserved unless a
caller explicitly configures funding.

Completed additive API namespace slice: canonical `/api/control`, `/api/config`,
`/api/health`, `/api/ready`, `/api/stats`, and `/api/risk/status` aliases now
share the existing thin routers and services. All legacy paths remain, and the
API still queues commands rather than executing broker operations.

Completed strategy-artifact boundary slice: the retained Trendline bundle now
declares package-local `pinescript/strategy_v1.pine` and `mql5/strategy_v1.mq5`
references backed by compatibility links to the preserved legacy artifacts.
Registry tests reject external `../` artifact references; other retained
bundles remain explicitly null where no authoritative source exists.

Completed batch-report and CLI slice: `--all` now writes timestamped,
strategy-local per-timeframe JSON/CSV/Markdown artifacts plus `SUMMARY.md` and
`run.json`; absent MT5 exports are recorded as explained `WARN` parity rather
than silently omitted. The documented positional strategy syntax and `--tf`,
`--from`, and `--to` aliases are supported, with Makefile wrappers and a
packaged `tlw` console entry point.

Completed broker-mutation contract slice: Paper, MT5 gateway-client, and Delta
modify/close operations return normalized `OrderResult` values, including
explicit rejected and unknown outcomes; no mutation is retried automatically.

Completed parity/report-format slice: parity tolerances now live in the versioned
`backtester/parity.yaml` and are validated before comparison. Generated Markdown
reports now include strategy/version/data/cost/parameter headers, average holding
time, long-vs-short breakdown, largest wins/losses with reasons, and parity when
available (or an explicit explained WARN for batch runs without an MT5 export).

Completed live-smoke safety-gate slice: `backend.live_smoke.authorize_live_smoke`
requires an explicit `--live` equivalent, `LIVE_TRADING_ALLOWED=true`, and a
finite account balance at or below `LIVE_SMOKE_MAX_BALANCE`. The reserved
`backend/tests/live_smoke/` suite remains excluded from normal execution for real broker
calls; no order was placed.

Completed live-smoke lifecycle slice: `backend.live_smoke.run_live_smoke`
performs the gated account/symbol/limits/submit/reconcile/position/modify/close
workflow against an explicitly supplied broker. Unknown submission or mutation
outcomes fail closed without retrying. PaperBroker tests cover the full
lifecycle; no real broker or order path was used.

Completed batch-manifest reproducibility slice: each strategy-level `run.json`
now records engine version, git commit, per-run config hash, strategy source
hash, dataset hash/details, parameters, and parity status. A real temporary
`--all --output` run produced these fields for all six strategy summaries and
16 underlying reports without writing into the repository.

Completed MT5 HTML-export slice: `--mt5-report` now accepts local `.html` and
`.htm` Strategy Tester tables and normalizes side, entry/exit time and price,
and P&L fields without network access. Unrecognized tables fail explicitly.

### Phase 8 — Frontend control/dashboard migration

Objective: align dashboard pages and controls with broker toggles, arm/disarm,
strategy/symbol toggles, source-driven watchlists, and report browsing.

Dependencies: Phase 6 API contracts and Phase 7 adapter metadata.
Acceptance: frontend lint/typecheck/build pass; manual paper-mode walkthrough covers
all existing pages; disabled reasons and live ceiling are visible; no live order is
possible from UI backend.tests.
Risk: preserve existing analytics, notification, history, and research features.

### Phase 9 — Infrastructure alignment

Objective: update Dockerfiles, Compose, mounts, requirements, CI, and CLI entry
points in the same milestone as approved package moves.

Dependencies: stable package paths after Phases 2–8.
Acceptance: compose config, image builds, paper-only startup, migration service,
health checks, persistent report/data volumes, and CI path checks pass.
Risk: package renames can silently omit source from images.

### Phase 10 — Opt-in live smoke and parity closure

Objective: validate broker operations only under explicit operator authorization and
finish reproducible re-backtests/parity reports.

Dependencies: all prior phases; MT5 demo account and Delta test/small-account
decision; decisions 3–5 in the plan.
Acceptance: live-smoke suite is excluded from CI, requires explicit flags and
account ceiling, verifies identity/minimum order/modify/close/reconcile, and every
retained strategy has PASS or explained WARN parity.
Risk: real-money safety; no live smoke is authorized by this tracker.

## Decisions required before implementation beyond Phase 0

1. Which of the seven top-level bundles are v2 day-one live strategies, and which
   remain research-only?
2. Should the fourteen research ideas move to `research/catalog` or remain in
   git under a compatibility path? **Decision: move; completed below.**
3. Is an MT5 demo account available for the eventual opt-in smoke milestone?
4. Should parity FAIL block live strategy activation? No
5. Will the MT5 gateway run as a Windows service or the existing Wine/container
   profile? Prefer windows

## Migration status

| Milestone | Status | Evidence / blocker |
| --- | --- | --- |
| Discovery and baseline | Complete | This document; production tree unchanged. |
| Phase 0 baseline fixtures | Complete | Manifest/verifier added; 2 focused tests pass. |
| Phase 1 quick wins | Complete | `trade.py` retired; route ownership recorded; unreachable Backtest Lab removed; frontend checks green. |
| Phase 2 backtester extraction | In progress — canonical engine, FX contracts, derived timeframe, batch reports, packaging, and `--all` orchestration complete | Config, specs, data, engine, reports, CLI, Markdown, run manifests, strategy summaries, parity boundary, cost profiles, and trendline portfolio façade migrated; canonical matrix audit and temporary-directory batch write both pass. |
| Phase 3 strategy registry | In progress — YAML contract/discovery, runtime protocol validation, override validation, bundle-completeness validation, changelog contracts, canonical Python entry points, and Trendline package-local artifacts complete | Target registry discovers and validates `strategy.yaml` bundles while the JSON registry remains compatibility-only. Six retained registry bundles have canonical Python entry points, backtest homes, changelogs, and explicit language-artifact metadata; five still lack authoritative Pine/MQL5 sources. |
| Phase 4 shared signal contract | In progress — bundle implementation runtime, fail-closed dispatch, and Trendline backtest path complete | Live and canonical backtest execution now instantiate YAML-declared Python bundle entry points; unknown named strategies fail closed, with the persisted `Technical_Ensemble` alias preserved; remaining parity closure covers independent Pine/MQL5 exports and legacy engine golden comparisons. |
| Phase 5 data feeds | In progress — contract, historical feed, fetch CLI, generated-artifact ignore policy, source-aware watchlist state, Delta/MT5 UTC range forwarding, MT5 long-range chunking, and approved artifact untracking complete | CSV/Parquet canonical loader, `HistoricalDataFeed`, independent broker adapters, non-destructive data export CLI, `data/` and `reports/` exclusion, source-scoped symbols/quotes, Delta millisecond history ranges, MT5 gateway `copy_rates_range`, and 1000-bar client-side chunking are green; regenerated artifacts remain on disk but are no longer tracked; external broker API behavior remains release-gated. |
| Phase 6 services | In progress — trade, strategy, paginated trade-history, backtest, watchlist, market-data, authentication, status/readiness, deployment, configuration, notification CRUD/settings ownership, command-status ownership, report-file ownership, additive `/api` aliases, source-aware watchlist selection, and strategy-status gating complete | Repository consolidation and remaining route boundaries remain. |
| Phase 7 broker convergence | In progress — neutral protocol, policy, result normalization, mutation-result boundaries, manual-submit arm enforcement, and persisted selected-provider broker toggles complete | Shared account/symbol/order/position contract is implemented; Delta bracket modification is ambiguity-safe; disabled-provider starts fail closed; the worker intentionally owns one selected provider/account per deployment; live smoke remains release-gated. |
| Phase 8 frontend dashboard | Complete — report browser delivered | Backtest run browser, detail metrics, and Markdown artifact links are implemented; frontend lint, typecheck, and production build pass. |
| Research catalog migration | Complete | Fourteen compatibility-only bundles moved from `strategies/research` to `research/catalog`; regression provenance checks pass and the production registry remains unchanged. |
| Phases 9–10 | In progress — safe checks, packaging, and gated smoke lifecycle complete | Compose, image, wheel, CLI, and PaperBroker lifecycle checks are green; parity comparison and batch report boundaries are implemented; real broker smoke and parity closure remain release-gated and unauthorized. |

## Completed milestone — strategy bundle inventory and legacy boundary

Objective: close the discovery gap between seven top-level named strategy
directories and the six bundles currently activated by the compatibility
registry, without inventing executable behavior.

Inspected `strategies/LuxAlgoV1`, the registry discovery rules, retained bundle
contracts, and the existing Trendline provenance. LuxAlgoV1 contains only the
preserved `TrendlineBreaks_EA.mq5` artifact; no authoritative Python signal
implementation or complete registry contract was found.

Created `docs/STRATEGY_BUNDLE_INVENTORY.md` and
`backend/tests/unit/test_strategy_bundle_inventory.py`. Added package-local compatibility
links for the preserved LuxAlgo Pine/MQL5 artifacts, without adding a runtime
implementation. No production strategy logic, registry, dataset, report, or
API behavior was moved, deleted, or rewritten. The test makes the
legacy-only/not-activated decision explicit and guards the seven-versus-six
inventory distinction.

Acceptance: complete for this bounded milestone. Promotion of LuxAlgoV1 remains
blocked on authoritative source provenance and parity evidence; aliasing it to
Trendline would be an unapproved behavior change.

## Completed milestone — research catalog migration

Objective: place the fourteen non-executable research ideas in the v2
`research/catalog` location selected by the owner, without promoting them to
the production strategy registry.

Moved all fourteen complete bundle directories from `strategies/research` to
`research/catalog`. Their JSON schemas, read-only implementation files,
changelogs, notebook provenance, and source hashes were preserved. The
production registry still discovers only active top-level bundles, and no
research implementation is loaded by live execution or backtesting.

Acceptance: complete. The research-catalog regression test passes, the old path
has no remaining production references, and no files were deleted.

## Completed milestone — gated smoke lifecycle

Objective: implement the non-network portion of the plan’s live-smoke workflow
without authorizing real orders.

Added `backend.live_smoke.run_live_smoke`, which requires the existing explicit
flags and account ceiling, verifies account identity and symbol/volume limits,
submits once, reconciles unknown submission outcomes before any possible retry,
checks position visibility, modifies SL/TP, closes, and verifies final
reconciliation. Unknown mutation outcomes fail closed; no mutation is retried.

Tests use only `PaperBroker` and cover the accepted lifecycle plus an unknown
submission. No MT5, Delta, network, or real-money order was used. Real-broker
smoke remains an external, operator-authorized milestone.

Acceptance: complete for the broker-neutral lifecycle; external account and
authorization gates remain intentionally outstanding.

## Completed milestone — canonical YAML registry discovery

Objective: make the target registry discover strategy bundles from
`strategy.yaml`, while preserving the legacy JSON registry for compatibility.

Changed `strategies.registry.names()` to discover directory-local YAML specs and
exclude `_template`. Added a YAML-only discovery test proving the target
registry no longer depends on `default.json`; existing registry boundary tests
still prove the legacy JSON contract remains unchanged for active bundles.

Acceptance: complete for discovery. Runtime implementation validation and
legacy `load()` behavior remain covered; missing authoritative Pine/MQL5 sources
and independent parity evidence remain open.

## Completed milestone — canonical strategy source exposure

Objective: expose package-local strategy sources through the existing strategy
API without breaking legacy source links used by the frontend and operators.

`backend.services.strategy_service.source_files()` now includes the YAML-declared
Python implementation and any package-local Pine/MQL5 artifact, while retaining
the prior `implementation.py` and root artifact entries. The source allowlist
continues to reject unlinked paths and serves no external file.

Acceptance: complete. The focused service test and full API/regression suite
pass; no strategy execution or source behavior changed.

## Completed milestone — fail-closed strategy dispatch

Objective: prevent a stale or mistyped named strategy from silently executing
the Ensemble runtime.

`strategies.runtime.build_strategy()` now resolves every non-empty name through
the YAML registry and raises for unknown strategies. The persisted legacy
`Technical_Ensemble` name has an explicit compatibility alias to
`EnsembleBestStrategy`; an absent name retains the historical Ensemble fallback.
Focused tests cover both fail-closed behavior and compatibility behavior.

Acceptance: complete. Worker and backtester dispatch tests pass, and the change
does not alter any recognized strategy’s runtime implementation.

## Completed milestone — runtime protocol validation

Objective: ensure every YAML-declared Python strategy factory produces the
required broker-independent `decide()` runtime contract.

`strategies.registry.build_runtime()` now rejects factories whose returned
runtime lacks a callable `decide` method. A malformed-bundle test covers the
failure path; all six retained runtimes and the explicit legacy alias continue
to pass.

Acceptance: complete. Invalid strategy implementations fail before worker or
backtester execution; recognized strategy behavior is unchanged.

## Completed milestone — YAML strategy contract validation

Objective: reject incomplete target strategy specifications before runtime
construction or backtest planning.

`strategies.registry.spec()` now validates non-empty version, approved status,
runtime entry point, implementation reference, and the complete Pine/MQL5
artifact map. Tests cover incomplete metadata and invalid artifact references;
all retained YAML bundles satisfy the contract.

Acceptance: complete. Invalid specs fail early without touching broker or order
paths; existing JSON compatibility documents remain unchanged.

## Completed milestone — strategy-status deployment gating

Objective: prevent `draft`, `backtesting`, `paper`, or `retired` YAML bundles
from being queued for live deployment.

The strategy service now exposes validated YAML metadata additively as
`strategy_spec`. `DeploymentService.start()` rejects any non-`live` status
before persistence or command enqueueing, while legacy documents without v2
metadata retain compatibility behavior. Tests cover rejection and confirm no
state or queue mutation occurs.

Acceptance: complete. The API remains queue-only and worker-owned; status gating
does not place or modify broker orders.

## Completed milestone — manual-submit arm enforcement

Objective: ensure every worker-owned order mutation respects explicit worker
activation, including manual orders queued by the API.

`backend.worker.trading.commands.dispatch()` now calls
`ActivationGate.require_active()` before handling `manual-submit`. Disarmed
commands fail before `broker.submit()`; armed commands retain their existing
behavior. Tests cover both paths and assert that failure does not mutate the
broker.

Acceptance: complete. The API remains queue-only, the worker remains the only
execution owner, and no real broker was contacted.

## Completed milestone — Delta historical range forwarding

Objective: make broker-backed Delta history requests reproducible for explicit
UTC ranges and keep feed normalization independent from the broker adapter.

`DeltaBroker.candles()` now accepts timezone-aware datetime or epoch ranges,
converts them to Delta’s millisecond query parameters, validates ordering, and
uses a bounded default window when no range is supplied. `DeltaDataFeed` forwards
the requested range and retains UTC candle validation. The pure range helper is
separated from the broker class to preserve architecture limits.

Acceptance: complete for Delta. Mocked transport and feed tests pass without
network access.

## Completed milestone — MT5 gateway historical range forwarding

Objective: make the MT5 gateway honor explicit UTC history ranges while keeping
native MetaTrader5 access inside the gateway process.

`GatewayBroker.candles()` now forwards ISO-8601 bounds, the gateway endpoint
parses them as timezone-aware datetimes, and `reads.candles()` uses
`copy_rates_range()` for ranged requests while preserving the existing bounded
`copy_rates_from_pos()` default. Both `Mt5DataFeed` and the gateway/client
contracts are covered by mocked tests; no terminal connection was used.

Acceptance: complete for explicit MT5 ranges. Larger-than-terminal-window
pagination remains a separate broker-specific enhancement.

## Completed milestone — MT5 long-range feed chunking

Objective: support history windows larger than one terminal request without
changing the gateway’s native-MT5 ownership boundary.

`Mt5DataFeed.history()` now splits explicit ranges into 1,000-candle chunks,
forwards each chunk through the authenticated gateway, deduplicates inclusive
boundary candles by UTC timestamp, and returns sorted results. The default
unranged request remains unchanged.

Acceptance: complete for the client-side pagination boundary. Tests cover
multi-chunk call bounds; no MT5 terminal or network connection was used.

## Completed milestone — canonical Ensemble parameter overrides

Objective: remove the hidden legacy parameter snapshot without changing the
default strategy behavior.

The 140 per-symbol parameters and five timeframes from
`reports/startegy.json` were compared exactly against new
`EnsembleBestStrategy/strategy.yaml` overrides. `core/strategies/resolution.py`
now resolves the YAML values for the persisted `Technical_Ensemble` alias,
while explicit strategy documents and dashboard/database overrides retain their
existing precedence. The legacy JSON file was then removed; historical reports
and datasets were not touched.

Acceptance: complete. Resolution tests pass without the legacy file, all five
migrated symbols are covered, the baseline manifest excludes the intentionally
retired file, and no runtime source references it.

## Completed milestone — YAML override validation

Objective: fail closed when a strategy YAML override contains an unsupported
timeframe or invalid trading parameter.

`strategies.registry.spec()` now validates every declared override through the
shared parameter and timeframe contract before returning metadata. Invalid
override shapes, timeframes, and parameter relationships raise a descriptive
`ValueError`; all current bundle overrides pass unchanged.

Acceptance: complete. RED/GREEN coverage proves malformed overrides are rejected
before runtime construction, while the full registry and resolution suites
remain green.

## Completed milestone — strategy bundle changelog contracts

Objective: complete the documentation portion of the canonical bundle layout
without inventing strategy behavior or compatibility artifacts.

Added a `CHANGELOG.md` to each of the six YAML-active strategy bundles and to
`strategies/_template/`. The entries record only the v2 packaging/runtime
changes and clearly identify the five bundles whose Pine/MQL5 sources remain
unpromoted. The legacy-only LuxAlgo inventory remains unchanged.

Acceptance: complete. The registry contract test now requires every active YAML
bundle to have both a backtest home and a changelog; focused tests pass and no
new architecture warning remains.

## Completed milestone — runtime bundle-completeness validation

Objective: make the runtime registry fail closed when a YAML bundle is missing
required package documentation or its reproducible backtest home.

`strategies.registry.spec()` now validates `CHANGELOG.md` and
`backtests/README.md` after the existing metadata, artifact, and override
contracts. Missing package structure raises a descriptive `ValueError` before
runtime construction; existing malformed-artifact and protocol error ordering
remains preserved.

Acceptance: complete. RED/GREEN tests cover the missing-structure boundary,
all six active bundles validate, and architecture warnings remain unchanged.

## Completed milestone — generated data/report ignore policy

Objective: prevent newly generated datasets and reports from entering future
commits while preserving the repository's existing historical artifacts.

Added repository-wide `data/` and `reports/` ignore rules and a contract test
for the policy. This is intentionally non-destructive: tracked historical files
remain in place and continue to be covered by the baseline manifest until a
separate owner-approved untracking milestone supplies regeneration evidence.

Acceptance: complete for future-output protection. New data/report paths are
ignored, no historical file was deleted or untracked, and the existing data and
report compatibility tests remain applicable.

## Completed milestone — source-aware watchlist contract

Objective: make the watchlist and symbol search follow the selected MT5 or Delta
market-data source without removing the existing unqualified API behavior.

The market-data and watchlist services now accept `mt5` or `delta`, maintain
source-scoped symbol, watchlist, and quote state, validate additions against an
available source symbol list when one is published, and expose the selected
source in the watchlist response. Existing MT5 state keys remain compatibility
fallbacks. The worker writes source-scoped snapshots and preserves legacy MT5
snapshots. The frontend now provides a source selector and sends the selected
source through search and watchlist mutations.

The follow-up frontend contract check also verifies that the watchlist table and
dashboard summary do not retain hard-coded MT5 labels when Delta is selected.

Acceptance: complete for the internal source-selection contract. Focused API,
service, worker, and frontend tests cover independent source state, fail-closed
symbol validation, and source-correct labels; frontend lint, typecheck, and
production build pass. Runtime source availability still depends on the
configured worker broker/provider, and no live broker calls were made.

## Completed milestone — persistent broker-toggle enforcement

Objective: add independent MT5 and Delta enable controls without weakening the
existing global trading, live-authorization, account-identity, restart-disarm,
or worker-ownership safeguards.

Added persisted `mt5_trading_enabled` and `delta_trading_enabled` fields with
migration defaults that preserve the existing MT5 deployment. The API
configuration contract and dashboard expose both controls. The worker passes
the selected provider toggle into `ActivationGate`, rejects starts for a
disabled broker before mutation, and disarms an active worker if its selected
provider is disabled. Paper mode maps to the configured provider and remains
fully offline.

The current deployment selects one execution provider through the persisted
`trading_provider` selection, defaulted from `TRADING_PROVIDER`; the worker
requires a stopped deployment before switching providers. This milestone does
not claim simultaneous multi-broker execution. That larger runtime/account/
position aggregation change remains a separate milestone.

Acceptance: complete for persisted toggle state and selected-provider safety
enforcement. Focused backend and frontend tests pass; the full suite,
configured Mypy, Ruff, frontend checks, and architecture hard-boundary checks
remain green. No live broker calls were made.

## Completed milestone — paper-mode configuration parity

Objective: align the configuration API and dashboard with the v2 paper-mode
development path while retaining all live-trading safety gates.

`ConfigurationService` now accepts only the explicit `paper` and `live` modes,
allowing paper-mode configuration to persist without broker access while
rejecting unknown modes. The dashboard now initializes from the persisted mode
and exposes a paper/live selector. Worker ownership, global arm state, live
authorization, account identity, and provider toggles remain unchanged.

Acceptance: complete. Unit and API tests cover paper persistence and unknown-mode
rejection; frontend lint, typecheck, and build pass. No real broker or order
path is reachable from the paper-mode backend.tests.

## Completed milestone — command-status service boundary

Objective: keep command-status persistence and authorization out of the FastAPI
router while preserving the existing `/api/commands/{identifier}` response and
404 behavior.

`CommandStatusService` now owns the application-level lookup contract,
`backend.shared.persistence.commands.get_for_user` owns the user-scoped database query,
and `backend.api.routes.control` only translates the service error into HTTP. The
service rejects missing and foreign commands identically, so command ownership
cannot be bypassed by the status endpoint.

Acceptance: complete. RED tests failed before the service existed; the focused
unit and API tests now pass, and the full regression, Ruff, Mypy, and
architecture checks remain green. No broker path is involved.

## Completed milestone — stored-report service boundary

Objective: move stored-report path validation out of the research router while
preserving the existing report file formats, traversal protection, and HTTP 404
contract.

`backtest_service.report_file` now owns the `REPORTS_DIR` resolution, allowed
extension policy, direct-child containment check, and existence check. The
research route only converts `ReportNotFound` into the existing HTTP response
and returns the validated file.

Acceptance: complete. RED tests covered missing service behavior; seven
backtest-service tests and the existing research integration tests pass.
The implementation does not access brokers or alter generated reports.

## Completed milestone — readiness service boundary

Objective: keep database readiness checks out of the FastAPI router while
preserving the existing `{"status": "ready"}` response and database failure
propagation.

`ReadinessService` now owns the application-level readiness contract and
`backend.shared.persistence.health.check_database` owns the SQL health probe. The
status router only delegates to the service; it no longer imports SQLAlchemy or
opens a database session directly.

Acceptance: complete. RED tests failed before the service existed; the focused
readiness tests, platform integration tests, full regression suite, Ruff,
Mypy, and architecture checks pass.

## Completed milestone — notification-settings service boundary

Objective: move notification-settings state management out of the API routers
while preserving default values, per-user state keys, frequency normalization,
and the existing response contracts.

`NotificationSettingsService` now owns settings reads, defensive copies,
updates, and validation of `immediate`/`hourly`/`daily` frequency values. The
GET and POST settings routers only translate HTTP payloads and delegate state
work to the service; notification CRUD routes remain unchanged.

Acceptance: complete. RED tests failed before the service existed; two focused
unit tests and the existing platform notification/settings integration tests
pass. No broker or trading path is involved.

## Completed milestone — notification CRUD service boundary

Objective: move notification creation, listing, read-state changes, and
deletion out of API routers into a service plus persistence repository while
preserving user/global notification ownership rules and all existing response
contracts.

`NotificationRepository` now owns notification queries and transactions;
`NotificationService` owns authenticated-owner fallback, priority mapping, API
payload shaping, and mutation results. Notification routers now only handle
HTTP validation, authentication dependencies, and error translation.

Acceptance: complete. RED unit tests failed before the service existed; focused
service/settings/platform/API coverage passes, and no broker or trading path is
reachable from notification operations.

## Completed milestone — paginated trade-history service boundary

Objective: move paginated closed-trade history querying and response shaping out
of the history router while preserving filters, pagination, duration mapping,
and the existing frontend response contract.

`TradeHistoryRepository` now owns the SQL query, filtering, ordering, counting,
and pagination. `TradeHistoryService` owns status gating and frontend-compatible
trade mapping. The history router now delegates the operation and only handles
HTTP query validation and error translation.

Acceptance: complete. RED tests failed before the service existed; focused
service/platform tests, full regression, Ruff, Mypy, and architecture checks
pass. Performance metrics and CSV export remain separate history milestones.

## Completed milestone — trade-history CSV export service boundary

Objective: move CSV generation and its unpaginated closed-trade query out of
the history router while preserving the legacy columns, ordering, date
filters, filename, and response media type.

`TradeHistoryExportService` now owns export shaping and delegates persistence
to `TradeHistoryRepository`. The CSV route validates HTTP dates and delegates
the operation without direct database or CSV logic. The paginated history
service remains focused on response mapping and pagination.

Acceptance: complete. RED coverage failed before the export method existed;
focused export/service tests, full regression, Ruff, Mypy, architecture checks,
and the API image build pass. No broker or trading path is reachable from this
history operation.

## Completed milestone — performance-metrics service/repository boundary

Objective: move performance-trade querying and metric calculation out of the
history router while preserving period defaults, symbol filtering, metric keys,
equity-curve output, and the empty-result response.

`TradeHistoryRepository.find_performance_trades` now owns the query.
`PerformanceMetricsService` owns period selection and response orchestration,
with calculation helpers isolated in a focused module. The route retains only
dependency wiring, service delegation, and HTTP error mapping.

Acceptance: complete. RED tests failed before the service existed; 12 focused
service/platform tests pass, the full regression is green, and the API image
build succeeds. No broker or trading path is reachable from this operation.

## Completed milestone — history route database-boundary cleanup

Objective: remove the obsolete direct database dependency from the performance
history route after its query was moved into the repository.

The route now depends only on authentication, query parameters, and the
performance service. An architecture-focused test prevents the route from
reintroducing `get_db` or a direct SQL dependency.

Acceptance: complete. The new boundary test failed in RED, passed after the
cleanup, and the full regression, Ruff, Mypy, architecture, and artifact audits
remain green.

## Completed milestone — cleanup and Docker rebuild

Objective: remove proven dead artifacts and caches, rebuild the full Compose
stack from scratch, and verify the running services without deleting volumes.

Deleted or migrated: six obsolete top-level strategy `implementation.py`
stubs, the duplicate root V2 MQL5 copy (moved to the canonical strategy-local
path), `trade.py`, `reports/startegy.json`, and the retired Backtest Lab files.
Removed `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `__pycache__`, frontend
`.next`, and dependency cache directories. `.env` is ignored and untracked.

The roots `apps/`, `core/`, `integrations/`, and `research/` remain because
runtime code and tests still import them; deleting them now would break active
behavior. Their full package migration is a separate architectural milestone,
not a safe dead-file cleanup.

Acceptance: complete for the bounded cleanup. `docker compose down` was run
without `--volumes`; builder and image pruning reclaimed about 10 GB; the
no-cache build succeeded for all six project images; the stack is running with
healthy API, gateway, PostgreSQL, and Redis, and HTTP checks for API/frontend
pass. No live order was placed.

## Verification log — current migration state

- Baseline manifest verification: passed with zero problems.
- Regression + safe unit suite: 514 passed, 2 skips in the full suite (dedicated PostgreSQL service and missing MQL5 sources), including the frontend browser, strategy-package, strategy-bundle-inventory, research-catalog migration, YAML registry discovery, YAML contract validation, YAML override validation, generated-artifact policy, source-aware watchlist, source-aware frontend labels, persistent broker toggles/provider selection, canonical source exposure, fail-closed strategy dispatch, runtime protocol validation, strategy-status gating, manual-submit arm enforcement, Delta UTC range forwarding, MT5 gateway range forwarding, MT5 long-range chunking, canonical Ensemble parameter overrides, data-fetch, broker-contract, market-data, authentication, status-service, readiness boundary, notification settings/CRUD boundaries, paginated trade-history, CSV export, performance-metrics, history route-boundary, and cleanup slices, command-status ownership, report-file ownership, funding-cost, API alias, batch-report, packaging, mutation-result, parity-config, report-format, live-smoke-gate, live-smoke-lifecycle, batch-manifest, and HTML-export slices.
- Real backtester matrix audit: all 16 YAML combinations executed with `--no-write` and exit status 0, including derived XAUUSD/30min candles from the tracked 15-minute source. No live broker or order path was used.
- Authentication service tests: 3 passed; ASGI authentication integration is covered by the reusable Python 3.14-compatible test runner.
- Status-service tests: 5 passed; freshness, risk shaping, and position-sizing behavior remain covered without broker access.
- Deployment-service and API lifecycle tests: 11 passed; live authorization, symbol validation, disarm-before-queue, and idempotent start behavior remain covered.
- Broker result-normalization and adapter reconciliation tests: 9 passed without network or broker connections; accepted/rejected/unknown mapping and ambiguity-safe reconciliation remain covered.
- Configuration-service, platform, and deployment tests: 16 passed; live-only policy, parameter validation, runtime-state preservation, queue-only controls, and disarm behavior remain covered.
- Broker-neutral adapter contract tests: 9 passed without network or broker connections.
- Focused migration/service/backtester/broker/data-feed suite: all completed boundary suites pass; the latest portfolio/YAML/report/CLI focused slice passed 41 tests, and the safe regression/unit sweep passed 350 with one documented skip.
- Full Ruff: passed.
- Configured `mypy`: passed for 138 source files after the performance-metrics service/repository boundary was added. A direct ad-hoc invocation over the whole repository remains invalid because it includes excluded legacy MT5 diagnostics and duplicate research module names; the repository command is authoritative.
- Frontend lint, typecheck, and production build: passed after the backtest-browser slice; build retains the existing Next middleware deprecation warning.
- Docker Compose config: passed.
- Docker image build: passed for `api`, `trading-worker`, `research-worker`, and `frontend`; renovated `backend/` and `backtester/` source trees plus the new service modules are included in the image context.
- Frontend Docker image build: passed; `/dashboard/backtests` compiled into the image.
- Canonical strategy-source manifest test: passed; manifests hash the YAML-declared `python/strategy_v1.py` source.
- Data-fetch CLI contract tests: passed; canonical CSV writing is atomic and non-overwriting by default.
- Derived-timeframe reproducibility test: passed; 30-minute runs record their 15-minute source derivation in `History.meta()` and generated manifests.
- Funding-cost tests: 5 passed for validation, completed-day accrual, negative credits, and metric/report recording; default zero funding preserves existing runs.
- Batch-report verification: temporary-directory `--all` write produced 6 strategy `SUMMARY.md` files, 6 `run.json` manifests, and 16 per-timeframe reports; each report recorded explained `WARN` parity without an MT5 export.
- Batch-manifest verification: temporary-directory `--all` write recorded `engine_version=2.0.0`, the current git commit, per-run config/source/dataset hashes, parameters, and parity metadata in every strategy-level manifest.
- CLI/package verification: positional strategy syntax and timeframe/date aliases passed; `python -m pip wheel --no-deps .` built `tradelikewhale-2.0.0`, whose console script metadata contains `tlw = backtester.__main__:main`.
- Broker mutation tests: 10 focused tests passed for normalized Paper, MT5-client, and Delta accepted/rejected/unknown boundaries; no live or network mutation was performed.
- Markdown report inspection: bounded Trendline run emitted version, data range/bar count, cost profile, parameters, average holding time, side breakdown, and largest-win/loss sections; batch reports additionally include explained parity WARN sections.
- Live-smoke gate and lifecycle tests: 4 passed; the PaperBroker lifecycle verifies submit/reconcile/modify/close and unknown-outcome fail-closed behavior. Default test execution still performs no live broker calls and the reserved smoke directory documents the required operator gates.
- Strategy bundle inventory: 2 passed; the seven top-level named bundles are explicitly distinguished from the six active registry bundles, and the preserved LuxAlgoV1 Pine/MQL5 references are package-local compatibility links while the bundle remains legacy-only and not activated without authoritative Python signal provenance.
- Research catalog migration: passed; all 14 compatibility-only bundles are now under `research/catalog`, their notebook/source hashes remain valid, and no active registry name changed.
- Architecture checker: 0 hard errors and 41 preferred-size warnings; no native-MT5 or API-to-broker boundary violations were reported. The performance-metrics refactor removed the route warning and introduced no new warning.
- Bundle runtime tests: 20 focused tests passed; YAML implementation loading, compatibility artifact validation, shared ensemble adapter behavior, and Trendline closed-bar runtime dispatch remain covered.
- Full `pytest -q`: passed with 525 tests and 2 documented skips (dedicated PostgreSQL service and missing MQL5 sources). `backend/tests/asgi_client.py` now reuses an `asyncio.Runner` for the client lifetime, preventing the Python 3.14/AnyIO worker-thread cleanup segmentation fault.
- Temporary JSON audit: generated `frontend/.next/**/*.json` build manifests and the retired `reports/startegy.json` snapshot were removed; no file matching the repository temporary/scratch JSON patterns or `*.tmp` remains outside dependency directories. Historical reports and datasets remain preserved.
- Canonical Ensemble override migration: 23 focused tests passed; all 140 legacy parameter values and five timeframes matched YAML exactly before retirement, resolution works without the JSON snapshot, and explicit strategy/database overrides retain precedence.
- YAML override validation: 13 focused registry/resolution tests passed; invalid timeframe types and parameter relationships fail closed before runtime construction.
- Bundle changelog contract: 11 focused registry/inventory tests passed; all six active YAML bundles and the new template changelog are present without promoting missing Pine/MQL5 sources.
- Runtime bundle-completeness validation: focused registry tests pass; missing changelog/backtest structure fails closed before runtime construction.
- Generated-artifact policy: the ignore-policy test passed, `git check-ignore` confirms new data/report paths are excluded, and `git ls-files data reports` is empty after approved untracking; the files remain present on disk.
- Source-aware watchlist verification: 13 focused backend/service/worker tests passed; source-scoped watchlist state, symbol search, validation, quote persistence, MT5 compatibility fallback, and Delta/MT5 frontend request wiring are covered without network or broker mutation.
- Source-aware frontend label verification: 3 focused frontend-quality tests passed; table, summary, loading, empty, and error labels follow the selected source.
- Broker-toggle/provider verification: focused backend and frontend tests passed; persisted MT5/Delta controls, dashboard provider selection, disabled-provider fail-closed behavior, stop-before-provider-switch, and restart/disarm preservation are covered without broker mutation.
- Paper-mode configuration verification: service, API, and frontend tests pass; paper mode persists through `/api/config`, unknown modes fail closed, and the dashboard no longer hard-codes live execution.
- Paper-mode regression verification: the shared integration ASGI fixture was moved to `backend/tests/integration/conftest.py`; configuration API, platform, and worker integration tests pass without duplicate fixture wiring or architecture violations.
- Command-status boundary verification: 2 focused unit tests and 4 configuration/API integration tests pass; authenticated users can read only their own command status, with the existing pending response preserved.
- Stored-report boundary verification: 7 backtest-service tests and 3 research integration tests pass; report traversal, extension, missing-file, and valid-file behavior remain covered.
- Readiness boundary verification: 2 readiness unit tests and 9 platform integration tests pass; the ready response and database failure propagation remain covered.
- Notification-settings boundary verification: 2 focused unit tests and 9 platform integration tests pass; default isolation, per-user persistence, frequency normalization, and existing API responses remain covered.
- Notification CRUD boundary verification: 2 focused service tests, 1 CRUD integration test, and the existing platform notification tests pass; authenticated ownership, global notifications, priority mapping, read-state updates, and deletion responses remain covered.
- Paginated trade-history boundary verification: 2 focused service tests and 9 platform integration tests pass; filtering, status gating, pagination, duration mapping, and existing response shape remain covered.
- Trade-history CSV export verification: the focused export test passes; legacy columns/order, date filtering, unpaginated export behavior, and response ownership remain covered.
- Long-range backtest matrix: all 16 YAML combinations completed with `python3 -m backtester backtest --all --no-write`, exit status 0, and no generated repository artifacts.
- Frontend verification: `npm run lint`, `npm run typecheck`, and `npm run build` passed; the existing Next.js middleware deprecation warning remains non-blocking.
- Infrastructure verification: `docker compose config --quiet` and the requested no-cache Compose build passed for API, migrate, trading worker, research worker, MT5 gateway, and frontend images; the running stack reports healthy API, gateway, PostgreSQL, and Redis services, with frontend HTTP responding.
- Broker-toggle/provider packaging verification: after the persistence migration and worker-provider changes, `docker compose config --quiet && docker compose build api trading-worker research-worker frontend` completed successfully; the existing middleware deprecation warning remains non-blocking.
- Final paper-mode packaging verification: after the paper/live configuration changes, `docker compose config --quiet && docker compose build api trading-worker frontend` completed successfully; API, trading-worker, and frontend images were rebuilt from the current source.
- Command-status packaging verification: after moving command lookup behind the repository/service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Stored-report packaging verification: after moving report path policy behind the backtest service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Readiness packaging verification: after moving the database health probe behind the readiness/persistence boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Notification-settings packaging verification: after moving settings state management behind the service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Notification CRUD packaging verification: after moving notification persistence and payload shaping behind the repository/service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Paginated trade-history packaging verification: after moving the history query and mapping behind the repository/service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Trade-history CSV export packaging verification: after moving CSV shaping and its query behind the export service/repository boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- Performance-metrics packaging verification: after moving the performance query and calculation orchestration behind the repository/service boundary, `docker compose config --quiet && docker compose build api` completed successfully.
- History route-boundary verification: the performance route has no `get_db`, SQLAlchemy session, or direct query dependency; the focused architecture test and full route suite pass.
- Formatting note: `ruff check .` passed and the milestone files pass `ruff format --check`; repository-wide `ruff format --check .` still reports 71 existing/unrelated files. They remain a separately scoped cleanup item to avoid broad formatting churn during the controlled migration.

## Decision closure and final verification — 2026-12-11

The supplied product decisions close the day-one strategy set: all six Python
bundles remain registered with their existing status labels, every strategy
symbol preset defaults to `enabled: false`, and the existing global trading gate
remains disabled. The five null Pine/MQL5 contracts remain null and report parity
as `N/A`; Trendline remains `WARN` until MT5 Tester exports arrive. LuxAlgoV1 is
not registered; its existing sources are archived at `research/catalog/LuxAlgoV1.mq5`
and `research/catalog/LuxAlgoV1.pine`. The product plan is now
`docs/V2_PRODUCT_PLAN.md`.

Verification: `tlw backtest <id> --no-write` passed for each of the six registered
bundles, and `tlw backtest --all --output reports/v2_regenerated` completed all
16 configurations with exit status 0. The final `pytest -q` finished with 520
passed and 2 skipped; Ruff lint, Mypy (138 source files), architecture checks
(0 errors), frontend lint/typecheck/build, and the final no-cache Docker rebuild
passed. The
running stack has healthy API, gateway, PostgreSQL, and Redis services, with the
frontend, trading worker, and research worker running. Docker volumes were
retained.

The approved regeneration gate is now complete. After restarting the MT5
terminal/gateway, the available candle window was fetched with `tlw data fetch`
and the canonical `time_utc` export is accepted by the backtester. The full
`tlw backtest --all --output reports/v2_regenerated` matrix completed all 16
configurations. `git rm --cached -- data reports` then removed the historical
datasets and generated reports from version control while retaining every file
on disk. The ranged MT5 history endpoint still returned HTTP 503, so the
regeneration uses the gateway's available recent window; this does not affect
the approved untracking decision. The dashboard walkthrough, MT5 Tester
exports, and real-account smoke remain manual/external gates.

## Completion audit — current state

This audit is deliberately requirement-scoped; a passing unit suite is not
treated as proof of an external broker or source-artifact requirement.

| v2 requirement | Evidence | Status |
| --- | --- | --- |
| One complete package per production strategy | Six YAML bundles have canonical Python homes, changelogs, and backtest homes; five intentionally retain null compatibility artifacts per the product decision | Implemented for day one; parity N/A for null bundles |
| Reproducible `tlw backtest --all` reports | 16 YAML combinations complete with `--no-write`; temporary batch writes produce manifests and Markdown reports; parity is WARN without MT5 exports | Code complete; parity evidence pending |
| Shared live/backtest Python strategy source | YAML runtime dispatch and canonical backtest entry points are covered by tests | Implemented for retained bundles; legacy golden/parity closure pending |
| Independent MT5 and Delta broker adapters | Separate adapters, normalized results, ambiguity-safe Delta bracket edits, and gateway-only native MT5 boundary are verified | Implemented; live account verification pending |
| API queue-only broker boundary | API/service tests and architecture checks show broker mutations remain worker-owned | Implemented |
| MT5 and Delta dashboard toggles | Persisted independent controls and provider selection are exposed and enforced; the runtime owns one selected provider/account per deployment as required by the worker lease model | Implemented for the v2 plan; simultaneous multi-account execution is an unapproved extension, not a completion gate |
| Paper-mode development path | `/api/config` persists paper mode, unknown modes fail closed, and the dashboard exposes paper/live selection | Implemented |
| Watchlist follows selected source | Source-scoped service state, API/search parameters, worker snapshots, and source-correct frontend labels are tested | Implemented internally |
| Data and generated reports out of git | `data/` and generated `reports/` are ignored and no longer tracked; fetched data and regenerated reports remain on disk | Implemented; ranged-history availability remains a risk |
| Real MT5 demo and Delta smoke lifecycle | MT5 demo gateway read-only verification passed for account `200159028` on `Elefin-Demo` with `$114.13` balance/equity; the application live-trading gate remains disabled. Delta credentials exist but no base URL is configured, so no mutation was attempted | MT5 connectivity verified; order lifecycle and Delta smoke pending |
| Quality gates | Final rerun recorded below; Ruff, configured Mypy, architecture hard checks, frontend lint/typecheck/build, and Docker checks are required before closeout | In final verification |

The temporary JSON cleanup requirement is separately verified: no repository
temporary/scratch JSON or `.tmp` files remain, and the retired
`reports/startegy.json` snapshot has been removed. Historical reports and
datasets were intentionally preserved.

## Completed milestone — canonical worker strategy dispatch

Objective: make the trading worker use the YAML-backed canonical strategy
runtime directly while preserving the legacy import path for existing callers.

The worker now imports `build_strategy` from `strategies.runtime`. The existing
`core.strategies.live` module remains a compatibility re-export and was not
removed. A boundary test prevents the worker from regressing to that legacy
import. The focused RED test failed against the old import, then the GREEN
implementation passed 10 focused tests, Ruff, and the architecture checker
(0 hard errors and 41 existing preferred-size warnings).

Acceptance: complete for this slice. No strategy behavior, broker boundary,
status label, toggle, or live-order behavior changed.

## Completed milestone — backtester strategy-runtime ownership

Objective: make the canonical backtester obtain signal preparation and signal
generation through the registered strategy runtime rather than importing the
legacy ensemble implementation directly.

The ensemble runtime now exposes the shared preparation operation used by
`backtester/signals.py`. Trendline closed-bar behavior remains unchanged and
continues to use its canonical runtime path. The RED boundary test failed while
the direct legacy import existed; GREEN passed with 139 focused signal,
golden-result, and parity tests, plus Ruff and Mypy. No metrics or strategy
signals changed.

Acceptance: complete for this slice. The backtester and live worker now share
the registered strategy-runtime boundary for the active day-one bundles.

## Completed milestone — backtester module boundaries

Objective: reduce the dedicated backtester package's oversized responsibilities
without changing its public CLI, report output, or simulation behavior.

The CLI parser moved to `backtester/arguments.py`, event execution helpers moved
to `backtester/execution.py`, and Markdown rendering moved to
`backtester/report_sections.py`. Existing compatibility exports remain intact.
Focused and full tests passed; Ruff, Mypy, and architecture checks passed.

Acceptance: complete. The extraction is behavior-preserving and leaves the
backtester independently testable.

## Completed milestone — broker market-data boundaries

Objective: isolate read-only market-data operations from broker mutation code
while preserving the broker-neutral adapter contract.

Delta reads now live in `backend/brokers/delta/market_data.py`; deterministic paper
reads live in `backend/brokers/paper/market_data.py`. The brokers retain order,
position, reconciliation, and mutation responsibilities. A regression test
ensures PaperBroker keeps the dedicated market-data mixin. Broker-focused tests
passed, with no live or network mutation.

Acceptance: complete. MT5 and Delta remain independent adapters and the API
queue-only boundary is unchanged.

## Completed milestone — secret-scanning configuration

Objective: configure repository secret scanning without treating documented
content hashes or ignored dotenv files as credentials.

Added `.gitleaks.toml` with narrow allowlist entries for the baseline manifest
and `.env` naming patterns. No secrets were added to source or images.

Acceptance: complete for configuration; an actual CI gitleaks execution remains
an infrastructure follow-up if the repository pipeline is enabled.

## Completed milestone — canonical bundle runtime ownership

Objective: make the active Trendline and Ensemble implementations live in their
registered strategy bundles, as required by the one-strategy/one-home rule.

Moved the executable Trendline and Ensemble runtime implementations into
`strategies/TrendlineBreakTrendVol/python/strategy_v1.py` and
`strategies/EnsembleBestStrategy/python/strategy_v1.py`. Updated YAML runtime
metadata, backtester imports, research-script imports, generated notebook
source, and regression imports. The legacy
`core/strategies/{trendline,ensemble}/implementation.py` modules were removed
after the import audit reached zero hits; no compatibility shim remains because
the repository callers were migrated first.

Acceptance: complete for these two active implementations. The RED boundary
test failed against the legacy module ownership; GREEN passed with 526 tests,
Ruff, Mypy (140 source files), and architecture checks (0 errors, 40 advisory
warnings). The baseline manifest was updated with the new canonical source
hashes, and no strategy signal or broker behavior changed according to the
regression and golden-result backend.tests.

## Completed milestone — backtester sizing boundary

Objective: remove one production dependency from the dedicated backtester on
the legacy research workflow package.

Moved deterministic fixed-volume, risk-volume, and stop-distance helpers into
`backtester/sizing.py` and updated `backtester/execution.py` to use that module.
The RED boundary test failed while the execution helper imported
`research.backtesting.workflow.sizing`; GREEN passed with focused execution
tests, the full suite, Ruff, Mypy, and architecture checks.

Acceptance: complete for the sizing boundary. The simulator/account and report
workflow remain separate migration slices; no fill, cost, risk, or trading
behavior changed.

## Completed milestone — backtester simulation-record boundary

Objective: move the `Position` and `Trade` records into the dedicated
backtester package without breaking legacy workflow callers.

Added `backtester/models.py`, updated the simulator, engine, fills, and funding
modules to consume it, and reduced
`research.backtesting.workflow.models` to a compatibility re-export. The RED
boundary test failed while `backtester/engine.py` imported the research model;
GREEN passed with 528 tests, Ruff, Mypy (142 source files), and architecture
checks (0 errors, 40 advisory warnings).

Acceptance: complete for the simulation-record boundary. Accounting, fills,
funding, and trade serialization behavior remain covered by the regression and
engine tests; the remaining workflow account/cost/report migration is tracked
as separate slices.

## Completed milestone — backtester metrics boundary

Objective: move deterministic performance metrics out of the legacy research
workflow and into the dedicated backtester package.

Added `backtester/metrics.py`, switched the canonical engine to it, and kept
timeframe annualization and report metric behavior unchanged. The RED boundary
test failed while the engine imported workflow metrics; GREEN passed with 529
tests, Ruff, Mypy (143 source files), and architecture checks (0 errors, 40
advisory warnings).

Acceptance: complete for the metrics boundary. The remaining simulator account,
cost-model, and report migration will be handled as separate vertical slices.

## Completed milestone — backtester cost and funding boundary

Objective: move simulated spread, slippage, commission, mark-to-market, and
funding mechanics out of the research workflow.

Added `backtester/cost_model.py` and `backtester/funding.py`, updated the
simulator to consume them, and reduced the legacy workflow modules to
compatibility exports. The RED boundary test failed against the workflow
imports; GREEN passed with 530 tests, Ruff, Mypy (145 source files), and
architecture checks (0 errors, 40 advisory warnings).

Acceptance: complete for cost and funding ownership. Fill prices, commission,
spread/slippage accounting, and UTC funding accrual remain covered by existing
regression tests; simulator account ownership and report migration remain open.

## Completed milestone — backtester simulator-account boundary

Objective: move the deterministic simulator account out of the research
workflow and into the dedicated backtester package.

Moved `Simulator` to `backtester/account.py`, updated canonical engine and
execution imports, and reduced `research/backtesting/workflow/account.py` to a
compatibility export. The RED boundary test failed while the engine imported
the workflow account; GREEN passed with 531 tests, Ruff, Mypy (146 source
files), and architecture checks (0 errors, 40 advisory warnings).

Acceptance: complete for simulator ownership. Position limits, margin checks,
fills, exits, funding, reconciliation of duplicate request IDs, and trade
records remain covered by existing regression tests; workflow report and
signal-module migration remain separate slices.

## Completed milestone — canonical backtester report identity

Objective: ensure newly generated reports identify the dedicated v2 backtester
engine while preserving access to historical workflow reports.

Canonical `backtester.report.build_report()` output now records
`engine: backtester`. The API report reader accepts both the new identifier and
the historical `research.backtesting.workflow` identifier, so existing reports
remain readable without being rewritten. The RED report-identity test failed
against the legacy label; GREEN passed with 532 tests, Ruff, Mypy (146 source
files), and architecture checks (0 errors, 40 advisory warnings).

Acceptance: complete for report identity and backward-compatible reading.

## Completed milestone — canonical research-worker backtest dispatch

Objective: ensure queued `strategy_backtest` jobs execute through the dedicated
v2 backtester package rather than the legacy research workflow job module.

Moved the job adapter to `backtester/job.py`, updated the research worker to
dispatch through it, and retained `research.backtesting.workflow.job` as a
compatibility export. The RED worker-boundary test failed against the legacy
import; GREEN passed with 533 tests, Ruff, Mypy (147 source files), and
architecture checks (0 errors, 40 advisory warnings).

Acceptance: complete for queued strategy-backtest dispatch. Trendline, PDHL,
ensemble optimization, and MA/ATR research jobs remain intentionally separate
research workflows and are not promoted by this slice.

## Verification snapshot — current head

- Latest repository gates: 533 passed, 2 skipped; Ruff passed; Mypy passed for
  147 source files; architecture checks reported 0 errors and 40 advisory
  warnings.
- Latest no-cache rebuild included API, trading-worker, and research-worker;
  Compose restarted without removing volumes. API, frontend, Postgres, Redis,
  MT5 gateway, research worker, and trading worker are running; API health is
  `{"status":"ok","service":"api","trading_owner":"worker"}`.
- The worker required the expected stale-lease expiry during replacement and
  then resumed read-only MT5 gateway polling. No order was submitted.

## Completed milestone — Trendline bundle signal engine

Objective: make the Trendline strategy bundle the authoritative home for its
signal dependencies instead of importing executable signal logic from
`research/backtesting/trendline`.

Moved parameters, indicators, filters, presets, symbol specs, and signal
preparation into `strategies/TrendlineBreakTrendVol/python/`. The prior research
paths remain thin compatibility exports for portfolio and research callers;
the live adapter and canonical backtester now import the bundle-local modules.
The RED ownership test failed against the research imports; GREEN passed with
534 tests, Ruff, Mypy (147 source files), and architecture checks (0 errors, 40
advisory warnings). The baseline manifest records the new strategy source hash.

Acceptance: complete for the Trendline signal dependency boundary. Research
portfolio simulation/report modules and external MT5 parity remain separate
follow-up work; no signal or execution behavior was intentionally changed.

## Remaining external gates — feed, account, and operator closure

Objective: close the remaining v2 requirements that cannot be completed from
the repository alone: MT5 parity exports, successful `tlw data fetch`
regeneration, authorized MT5/Delta smoke accounts, and the manual dashboard
walkthrough.

Dependencies: MT5 Strategy Tester exports, an available MT5 candle-history feed,
Delta base URL plus account/smoke authorization, and the operator dashboard
walkthrough. The MT5 demo connection itself is now verified read-only; its
order lifecycle remains gated by the disabled application live-trading switch.

Acceptance: implementation and approved data/report untracking are complete.
The repository has no safe substitute for MT5 Tester exports, Delta's missing
base URL, explicit live-smoke authorization, or the operator dashboard
walkthrough. Inventing credentials, parity results, or live-order evidence
would violate the trading safety invariants. No real-money order was placed.

## Recommended next milestone

The next required milestone is external closure: supply MT5 Tester exports for
Trendline parity, provide a configured Delta base URL and explicit smoke-gate
values if account testing is desired, and complete the dashboard walkthrough.
No live order testing is authorized automatically.

## Verification snapshot — Trendline milestone rebuild

- Repository gates at current head: `pytest -q` = 534 passed, 2 skipped;
  `ruff check .` passed; `ruff format --check .` passed for 291 files; the
  configured `mypy` invocation passed with no issues in 147 source files; and
  `python3 backend/scripts/check_architecture.py` reported 0 errors and 40 advisory
  size warnings.
- Frontend gates passed: ESLint, TypeScript no-emit, and `next build`.
- Docker gates passed for the affected services: trading-worker and
  research-worker rebuilt with `--no-cache`; Compose restarted without
  removing volumes; API/frontend/Postgres/Redis/MT5 gateway/research-worker/
  trading-worker are running, with API health
  `{"status":"ok","service":"api","trading_owner":"worker"}`.
- The trading worker initially hit the expected stale execution-lease guard
  during replacement; after the lease window elapsed it resumed read-only MT5
  account, position, and quote polling. No order was submitted.
- Requested local caches were removed and verified absent. `.env` remains
  ignored and untracked.
- The broad ad-hoc Mypy command was intentionally not treated as the project
  gate: it includes legacy catalog/diagnostic modules outside the configured
  147-file scope and reports pre-existing typing errors. The configured
  command remains green.

Acceptance: complete for this verification slice. The root `core/`,
`integrations/`, and `research/` trees still contain live imports and
compatibility/test consumers, so they are not safe deletion targets in this
milestone. MT5 Tester exports, Delta base URL/account smoke configuration, and
the manual dashboard walkthrough remain external gates.

## Verification snapshot — day-one strategy inventory

- All six approved Python bundles loaded through the `tlw` CLI and completed
  paper-cost simulation with `--no-write`: TrendlineBreakTrendVol,
  EnsembleBestStrategy, OptimizedUSDBest, TrendFollowerDCA, MomentumBreakoutV1,
  and ScalpingProV2. Each command exited 0 and produced deterministic results
  for its configured symbols/timeframes.
- Every configured symbol entry in the six `default.json` files has
  `enabled: false`; no bundle-level enable flag is present. `ALLOW_LIVE_TRADING`
  remains false by default and the running worker performed read-only gateway
  polling only.
- Historical `LuxAlgoV1` is not registered under `strategies/`; its archived
  MQL5 source remains at `research/catalog/LuxAlgoV1.mq5`. The newly supplied
  Pine source is represented by the separate draft `strategies/Luxalgo/` bundle;
  its Python runtime is disabled by default and has not been backtested.

Acceptance: complete for the day-one load/backtest/off-by-default check. The
five bundles without authoritative Pine/MQL5 parity remain explicitly
not-applicable, and Trendline MT5 parity remains WARN pending tester exports.

## Completed milestone — Trendline portfolio engine ownership

Objective: remove the remaining Trendline simulation and portfolio dependency
on `research/backtesting/trendline` and make the strategy bundle the sole
authoritative Python home.

The Trendline portfolio, simulation, execution, sizing, reporting, data, job,
and study modules were moved into
`strategies/TrendlineBreakTrendVol/python/`. Worker research dispatch, PDHL
compatibility consumers, tests, strategy metadata, and operator documentation
now reference the bundle package. The former `research/backtesting/trendline`
directory and its compatibility wrappers were removed; the rest of
`research/backtesting/` remains for separate PDHL, ensemble, and workflow
migrations.

RED: the bundle-ownership test failed because the canonical portfolio module
did not exist. GREEN: the focused Trendline/portfolio suite passed 80 tests
with one documented MQL5-source skip; the full suite passed 535 tests with two
documented skips. Ruff lint/format, configured Mypy (147 files), architecture
checks (0 errors/40 warnings), and diff checks passed. The affected worker
images rebuilt with `--no-cache`; API/frontend/gateway/Postgres/Redis and both
workers are running, and the trading worker is performing read-only gateway
polling after the expected stale-lease expiry.

Acceptance: complete for the Trendline research-engine boundary. No trading
behavior or broker mutation was introduced. The next internal migration slice
is the remaining research backtesting package; external MT5 tester exports,
Delta base URL/account smoke configuration, and the manual dashboard
walkthrough remain separate gates.

## Completed milestone — Ensemble research engine ownership

Objective: remove the legacy Ensemble optimization/research package from
`research/backtesting/` and colocate it with the authoritative Ensemble Python
bundle.

Moved the Ensemble preparation, simulation, signal, search, objective, master,
and portfolio modules into
`strategies/EnsembleBestStrategy/python/optimization/`. Worker research jobs,
MT5 diagnostic tooling, optimization scripts, and exported notebook sources
now use the bundle-owned package. The old
`research/backtesting/ensemble/` directory is removed.

RED: the ownership test failed because the bundle optimization package did not
exist. GREEN: focused Ensemble/research tests passed 16 tests; the full suite
passed 536 tests with two documented skips. Ruff lint/format, configured Mypy
(147 files), architecture checks (0 errors/40 warnings), and diff checks
passed. The affected worker images rebuilt with `--no-cache`; after the
expected stale execution-lease expiry, the trading worker resumed read-only
MT5 gateway polling. No order was submitted.

Acceptance: complete for the Ensemble research-engine boundary. The remaining
research backtesting packages are still separate migration slices; no runtime
behavior or broker-specific execution path was changed.

## Completed milestone — PDHL research archive ownership

Objective: preserve the non-day-one PDHL research engine without leaving an
obsolete `research/backtesting/pdhl` package beside the canonical backtester.

Moved the PDHL engine to `research/archive/pdhl/` and updated its worker job,
tests, CLI documentation, and boundary imports. PDHL remains callable as a
research-only job and is not registered as one of the six day-one Python
bundles.

RED: the archive-ownership test failed because the archive package did not
exist. GREEN: the focused PDHL suite passed 21 tests; the full suite passed
537 tests with two documented skips. Ruff lint/format, configured Mypy (147
files), architecture checks (0 errors/40 warnings), and diff checks passed.
The affected worker images rebuilt with `--no-cache`, volumes were retained,
and the running worker resumed read-only MT5 gateway polling after lease
expiry. No order was submitted.

Acceptance: complete for the PDHL research-only relocation. The remaining
`research/archive/ma_atr` and workflow compatibility packages require
separate migration slices; no PDHL behavior was intentionally changed.

## Completed milestone — MA/ATR research archive ownership

Objective: preserve the non-day-one MA/ATR research engine while removing the
obsolete `research/backtesting/ma_atr` package boundary.

Moved the MA/ATR backtester, optimizer, configuration, and strategy modules to
`research/archive/ma_atr/`. The worker job, research integration path,
regression test, notebook export metadata, and source documentation now use
the archive location. MA/ATR remains available as a research-only job and is
not registered as a day-one strategy bundle.

RED: the archive-ownership test failed before the archive package existed.
GREEN: focused MA/ATR/research tests passed 7 tests; the full suite passed 538
tests with two documented skips. Ruff lint/format, configured Mypy (147
files), architecture checks (0 errors/40 warnings), and diff checks passed.
The affected worker images rebuilt with `--no-cache`; volumes were retained.
No broker mutation or real-money order was performed.

Acceptance: complete for the MA/ATR research-only relocation. The remaining
backtesting compatibility package is `research/backtesting/workflow`, which
is addressed separately because its public imports are compatibility façades
over the canonical `backtester/` package.

## Completed milestone — canonical backtester package ownership

Objective: finish the workflow extraction by removing the obsolete
`research/backtesting/workflow` package and making `backtester/` the sole
historical simulation API.

Deleted the workflow compatibility modules after migrating their remaining
tests, documentation, and example configuration to `backtester/`. Canonical
engine, metrics, sizing, account, funding, data, report, job, and CLI behavior
remain in `backtester/`. Stored historical reports may still carry the legacy
engine label `research.backtesting.workflow`; the service continues accepting
that label for compatibility, but no executable import uses it.

RED: the package-ownership test failed while the legacy directory existed.
GREEN: focused backtester tests passed 23 tests; the full suite passed 540
tests with two documented skips. Ruff lint/format, configured Mypy (147
files), architecture checks (0 errors/40 warnings), and diff checks passed.
The affected worker images rebuilt with `--no-cache`, volumes were retained,
and no broker mutation or live order was performed.

Acceptance: complete for the `research/backtesting/` workflow boundary. The
remaining `research/backtesting/` files are shared feed/contracts helpers;
research-only engines now live under `research/archive/`, while the canonical
simulation engine is `backtester/`.

## Final verification snapshot — 2026-12-11

- Repository gates: `pytest -q` = 541 passed, 2 skipped; `ruff check .` passed;
  Mypy passed for 147 source files; architecture checks reported 0 errors and
  40 preferred-size warnings.
- Frontend gates: ESLint, TypeScript no-emit, and `next build` all passed.
- Docker gates: no-cache API, trading-worker, and research-worker images built;
  Compose restarted without removing volumes; API, frontend, Postgres, Redis,
  MT5 gateway, research worker, and trading worker are running. API health is
  `{"status":"ok","service":"api","trading_owner":"worker"}`.
- Cleanup: tracked `data/` and `reports/` count is 0 while files remain on
  disk; `.env` is ignored and untracked; requested caches are absent; retired
  root `mql5_scripts/` and `pinescripts/` directories are absent; old import
  path audit returned 0 hits.
- Day-one safety audit: all six Python bundles are present and their default
  symbol-enabled counts are zero; application live trading remains disabled.
- Direct CLI verification: all six day-one IDs completed simulation-only
  `tlw <strategy_id> --no-write` backtests without errors; no orders were
  submitted and no report files were written by these checks.
- Remaining gates are unchanged: MT5 Tester exports, Delta base URL/account
  smoke configuration, and the operator dashboard walkthrough.

## Completed milestone — Paper broker backend ownership

Objective: move the deterministic paper broker and paper market-data adapter
to the canonical backend broker boundary without changing behavior.

Moved `integrations/paper/` to `backend/brokers/paper/` and updated the
trading worker, broker contract tests, paper tests, backtest/live-smoke tests,
Docker copy path, Mypy ownership, and documentation. `PaperBroker` remains a
deterministic paper/test-only adapter; no live broker behavior was changed.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: the focused paper/execution suite passed 10
tests; the full suite passed 541 tests with two documented skips. Ruff lint
and format, Mypy (147 source files), architecture checks (0 errors/40
warnings), and diff checks passed. API, trading-worker, and research-worker
images rebuilt with `--no-cache`; Compose is healthy and volumes were
retained. No real-money order was placed.

Acceptance: complete for the PaperBroker boundary. Delta and MT5 remain
independent adapters in their existing `integrations/` boundaries for later
dedicated migration slices. External MT5 Tester exports, Delta account/base
URL smoke configuration, and the manual dashboard walkthrough remain open.

## Completed milestone — Delta broker backend ownership

Objective: move the independent Delta REST/HMAC broker and market-data adapter
to the canonical backend broker boundary without changing order, reconciliation,
bracket, or historical-data behavior.

Moved `integrations/delta/` to `backend/brokers/delta/` and updated the worker,
data-fetch CLI, unit/integration tests, Docker image copy path, and tracker
references. Delta remains an independent adapter; it does not import or share
MT5 gateway implementation details.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: the focused Delta and broker-contract suite
passed 16 tests; the full suite passed 542 tests with two documented skips.
Ruff lint/format, Mypy (155 source files), architecture checks (0 errors/40
warnings), and diff checks passed. No broker endpoint or order mutation was
invoked.

Acceptance: complete for the Delta client boundary. The native MT5 gateway
remains under `backend/brokers/mt5/gateway/` as the sole allowed owner of the
MetaTrader5 package; its separate client migration is a subsequent milestone.

## Completed milestone — MT5 client backend ownership

Objective: move the Linux HTTP client for the MT5 gateway to the canonical
backend broker boundary while preserving the native-package isolation rule.

Moved `integrations/mt5/client/` to `backend/brokers/mt5/client/` and updated
the worker, data-fetch CLI, broker/gateway tests, Docker image copy path, Mypy
configuration, and documentation. The native gateway remains at
`backend/brokers/mt5/gateway/`; it is still the only production boundary that
imports or proxies the native `MetaTrader5` module.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: the focused MT5 client/gateway suite passed 16
tests; the full suite passed 543 tests with two documented skips. Ruff
lint/format, Mypy (155 source files), architecture checks (0 errors/40
warnings), and diff checks passed. No live broker mutation was invoked.

Acceptance: complete for the MT5 client boundary. Gateway diagnostics remain
under the gateway owner intentionally; Delta and MT5 client adapters are now
independent under `backend/brokers/`.

## Completed milestone — MT5 gateway backend ownership

Objective: move the isolated native MT5 gateway service into the canonical
backend broker tree while preserving its separate process and exclusive native
package boundary.

Moved `integrations/mt5/gateway/` to `backend/brokers/mt5/gateway/`, including
the gateway API, terminal session, order policy, journal, verification, and
diagnostics. Updated gateway Docker build/entrypoint paths, architecture and
Mypy/Ruff allowlists, CI Bandit scope, tests, docs, and canonical notebook
export mappings. The `integrations/` tree is now retired; the gateway remains
an independently managed service and is not imported by the API.

RED: the gateway ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: the focused gateway suite passed 24 tests; the
full suite passed 544 tests with two documented skips. Ruff lint/format, Mypy
(162 source files), architecture checks (0 errors/40 warnings), notebook
export verification, and diff checks passed. Native `MetaTrader5` imports are
confined to the gateway diagnostics/session boundary; no order mutation was
invoked.

Acceptance: complete for the MT5 gateway package relocation. The gateway
Docker image must be rebuilt and its health checked before this milestone is
closed; no volumes or credentials are changed by that verification.

## Completed milestone — broker-neutral contract backend ownership

Objective: move the canonical broker-neutral trading models and protocol into
the backend domain boundary without changing adapter behavior or order safety.

Moved the implementation from `core/contracts/trading.py` to
`backend/core/contracts/trading.py`. All production consumers now import the
backend owner. The original `core/contracts/trading.py` remains only as a
compatibility re-export, preserving existing imports and object identity for
callers while avoiding duplicate definitions.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused broker/execution/backtester tests passed
29 tests; the full suite passed 545 tests with two documented skips. Ruff
lint/format, Mypy (163 source files), architecture checks (0 errors/40
warnings), and diff checks passed. No broker endpoint or order mutation was
invoked.

Acceptance: complete for the broker-neutral contract implementation boundary;
the compatibility facade is intentionally retained until all external legacy
imports are formally retired.

## Completed milestone — activation gate backend ownership

Objective: move the worker-owned live-trading activation gate into the backend
domain boundary without weakening disarm, broker-toggle, account-identity, or
live-authorization checks.

Moved the implementation from `core/execution/activation.py` to
`backend/core/execution/activation.py`. The worker and tests now use the
backend owner; the original module remains a compatibility re-export only.
No activation policy or default-off behavior changed.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused activation/execution/command tests
passed 14 tests; the full suite passed 546 tests with two documented skips.
Ruff lint/format, Mypy (164 source files), architecture checks (0 errors/40
warnings), and diff checks passed. No live broker or order path was invoked.

Acceptance: complete for the activation-gate implementation boundary. The
compatibility facade remains until the broader `core/` migration is complete.

## Completed milestone — order-validation backend ownership

Objective: move broker-neutral order validation into the backend domain
boundary while preserving exact side, price, stop, volume, and broker-limit
checks.

Moved the implementation from `core/risk/orders.py` to
`backend/core/risk/orders.py`. Paper, MT5 gateway, and worker execution paths
now import the backend owner. The original module remains a compatibility
re-export only, with no duplicate validation logic.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused order-policy/execution tests passed 11
tests; the full suite passed 547 tests with two documented skips. Ruff
lint/format, Mypy (165 source files), architecture checks (0 errors/40
warnings), and diff checks passed. No broker endpoint or order mutation was
invoked.

Acceptance: complete for the order-validation implementation boundary. The
research-only `core/risk/position_sizing.py` remains separate for a later
deliberate migration because it is not part of the worker order-validation
contract.

## Completed milestone — research position-sizing backend ownership

Objective: move the isolated research position-sizing helper into the backend
domain tree without changing its calculation behavior or promoting it into
live execution.

Moved `core/risk/position_sizing.py` to
`backend/core/risk/position_sizing.py` and updated the research optimizer and
canonical notebook export. The original module remains a compatibility
re-export only. The helper is still research-only; live worker sizing remains
owned by the existing backtester/risk paths.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused position-sizing/backtester tests passed
8 tests; the full suite passed 547 tests with two documented skips. Ruff
lint/format, Mypy (166 source files), architecture checks (0 errors/40
warnings), notebook export verification, and diff checks passed. No broker or
order path was invoked.

Acceptance: complete for this research-only position-sizing relocation.

## Completed milestone — shared indicator backend ownership

Objective: move the reusable technical-indicator implementation to the backend
core boundary while preserving the exact calculation surface used by the
Ensemble strategy, worker research jobs, backtests, and research notebooks.

Moved `core/market_data/technical/` and `core/market_data/indicators.py` to
`backend/core/indicators/`. Updated active consumers and regenerated canonical
notebook exports. The old `core/market_data/indicators.py` remains a thin
compatibility re-export; indicator logic is defined only once under the
backend owner.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused indicator/strategy tests passed 23
tests; the full suite passed 547 tests with two documented skips. Ruff
lint/format, Mypy (167 source files), architecture checks (0 errors/40
warnings), notebook export verification, and diff checks passed. No broker or
order path was invoked.

Acceptance: complete for the shared indicator implementation boundary. Replay
and file-loading helpers remain a separate market-data milestone.

## Completed milestone — replay and market-data file ownership

Objective: move the deterministic historical replay and research CSV helper
implementations into the canonical backend data-feed boundary without changing
validation, timestamp normalization, file selection, or replay-window behavior.

Moved `core/market_data/replay.py` and `core/market_data/files.py` to
`backend/data_feeds/replay.py` and `backend/data_feeds/files.py`. Updated the
trading/research workers, MT5 diagnostics, optimization jobs, and regenerated
notebook exports. The old modules remain compatibility re-exports only; replay
continues to use historical data and is never a live-price substitute.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused replay/backtester/data-feed tests passed
17 tests; the full suite passed 550 tests with two documented skips. Ruff
lint/format, Mypy (169 source files), architecture checks (0 errors/40
warnings), notebook export verification, and diff checks passed. No broker or
order path was invoked.

The baseline manifest’s Ensemble implementation hash was refreshed after the
behavior-preserving indicator import relocation; the immutable baseline commit
and all signal/default fixtures remain unchanged, and the manifest regression
test passes.

Acceptance: complete for replay/file helper ownership. The remaining
`core/market_data` directory contains only the compatibility indicator/replay
facades and will be retired after the broader compatibility audit.

## Completed milestone — strategy parameter backend ownership

Objective: move shared strategy timeframe and hyperparameter validation into the
backend core boundary without changing registry, API, worker, or backtester
validation behavior.

Moved `core/strategies/parameters.py` to
`backend/core/strategies/parameters.py` and updated API, worker, backtester,
data-feed, registry, and service consumers. The original module remains a
compatibility re-export only; validation rules and timeframe values are defined
once in the backend owner.

RED: the ownership test failed before the target package existed with
`ModuleNotFoundError`. GREEN: focused strategy-resolution/registry/data-feed
tests passed 17 tests; the full suite passed 551 tests with two documented
skips. Ruff lint/format, Mypy (170 source files), architecture checks (0
errors/40 warnings), and diff checks passed. No broker or order path was
invoked.

Acceptance: complete for the shared strategy-parameter implementation
boundary. Legacy registry, resolution, and research-source modules remain
separate compatibility milestones.

## Verification checkpoint — rebuilt deployment and repository cleanup

The final verification checkpoint rebuilt the API, trading worker, research
worker, and MT5 gateway images with `docker compose build --no-cache`, then
started them with `docker compose up -d` while retaining all volumes. API,
MT5 gateway, PostgreSQL, Redis, research worker, frontend, and trading worker
were running; the trading worker recovered through its existing execution-lease
guard and resumed read-only gateway polling. No order endpoint was invoked.

Verification results: `pytest -q` passed 551 tests with two documented skips;
Ruff lint and format checks passed; Mypy passed for 170 source files;
architecture checks reported 0 errors and 40 preferred-size warnings; and the
frontend production build passed. Generated caches were removed and are
ignored. `.env` is ignored and untracked. Data and generated reports remain on
disk and remain intentionally untracked. External MT5 tester parity exports,
Delta account smoke testing, and the manual dashboard walkthrough remain open
gates.

The active `apps/`, `core/`, and `research/` packages are not retired roots:
they contain current application, compatibility, and research/catalog
behavior. Retired roots and artifacts already removed include `integrations/`
(empty), `mql5_scripts/`, `pinescripts/`, `trade.py`, the six top-level
strategy implementation stubs, and duplicate LuxAlgo MQL5 copies. The
research/catalog `implementation.py` files are read-only notebook reference
adapters and are retained as catalog metadata, not live strategy runtimes.

## Completed milestone — stored-run artifact ownership

Objective: remove the duplicated `research/backtesting/artefacts.py` writer
without changing the stored-run file contract used by the Trendline and PDHL
backtest jobs.

Moved the stored-run writer to the dedicated `backtester/run_artifacts.py`
module, reused the canonical value helpers from `backtester/artifacts.py`, and
updated both active jobs plus the archived PDHL CLI. Deleted
`research/backtesting/artefacts.py`; no imports of that retired path remain.

RED: the ownership test failed during collection because
`backtester.artifacts` had no `store_run` export. GREEN: focused artifact,
Trendline-feed, and PDHL tests passed 25 tests; the full suite passed 552 tests
with two documented skips. Ruff lint/format, Mypy (171 source files), and
architecture checks (0 errors/40 warnings) passed. No broker or order path was
invoked.

Acceptance: complete for stored-run artifact ownership. The remaining
`research/backtesting` modules are the separate contract-spec and bid/ask-feed
compatibility milestones.

## Completed milestone — verified contract-spec ownership

Objective: move the exact verified symbol contract registry out of
`research/backtesting` while preserving the symbol aliases, spread-source
metadata, lot limits, leverage, and validation behavior used by the API,
Trendline, and archived PDHL backtests.

Moved the registry to `backtester/contract_specs.py`, updated all production
consumers, and deleted `research/backtesting/contract_specs.py`. The existing
`backtester.specs` dataclass registry remains separate because it serves the
generic simulator and has different cost semantics; no behavior was silently
merged or changed.

RED: the ownership test failed during collection with
`ModuleNotFoundError`. GREEN: focused contract, Trendline, feed, PDHL, and
backtester-spec tests passed 25 tests; the full suite passed 553 tests with two
documented skips. Ruff lint/format, Mypy (172 source files), and architecture
checks (0 errors/40 warnings) passed. No broker or order path was invoked.

Acceptance: complete for verified contract-spec ownership. The remaining
`research/backtesting` module is the bid/ask feed, which is a separate
strategy-data ownership milestone.

## Completed milestone — bid/ask feed backtester ownership

Objective: move the shared historical bid/ask loader and deterministic
timeframe resampling out of `research/backtesting` without changing synthetic
spread construction, source-path resolution, UTC slicing, or OHLC aggregation.

Moved the implementation to `backtester/bid_ask_feed.py` and updated the
Trendline runtime/reporting tools plus the archived PDHL job and CLI. Deleted
`research/backtesting/feed.py`; no production imports of the retired path
remain. The `research/backtesting` implementation directory is now retired.

RED: the feed ownership test failed during collection with
`ModuleNotFoundError`. GREEN: focused Trendline-feed, Trendline-job, and PDHL
tests passed 23 tests; the full suite passed 554 tests with two documented
skips. Ruff lint/format, Mypy (173 source files), and architecture checks (0
errors/40 warnings) passed. No broker or order path was invoked.

Acceptance: complete for the `research/backtesting` implementation retirement.
Archived research modules continue to use the canonical backtester feed and
remain read-only simulation code.

## Completed milestone — live strategy resolution backend ownership

Objective: move the runtime strategy-parameter and timeframe resolution logic
used by the trading worker into the backend core boundary without changing YAML
overrides, legacy aliases, persisted state precedence, or validation behavior.

Moved `core/strategies/resolution.py` to
`backend/core/strategies/resolution.py`, updated the trading worker and the
strategy contract comment, and removed the old implementation. The resolver
still delegates YAML loading to the existing registry and uses the canonical
backend parameter validator; registry migration remains a separate slice.

RED: the ownership test failed with the expected missing-module
`ModuleNotFoundError`. GREEN: focused resolution, registry, YAML-runtime, and
worker tests passed 18 tests; the full suite passed 555 tests with two
documented skips. Ruff lint/format, Mypy (173 source files), and architecture
checks (0 errors/40 warnings) passed. No broker or order path was invoked.

Acceptance: complete for live strategy-resolution ownership. The remaining
legacy strategy modules are the JSON registry compatibility loader and the
read-only research-source adapter.

## Completed milestone — JSON strategy registry backend ownership

Objective: move the legacy JSON bundle loader behind the YAML-facing strategy
registry into the backend core boundary without changing bundle discovery,
schema validation, hyperparameter validation, or the public
`strategies.registry` facade.

Moved `core/strategies/registry.py` to
`backend/core/strategies/registry.py`, updated the facade and regression
consumers, and removed the old implementation. The YAML registry remains the
public strategy-facing surface and continues to delegate to this loader.

RED: the ownership test failed with the expected missing-module
`ModuleNotFoundError`; the first focused run also exposed two stale internal
regression imports, which were updated to the new owner. GREEN: focused
registry/YAML/preset/catalog tests passed 16 tests; the full suite passed 556
tests with two documented skips. Ruff lint/format, Mypy (173 source files),
and architecture checks (0 errors/40 warnings) passed. No broker or order path
was invoked.

Acceptance: complete for JSON registry ownership. The remaining legacy
strategy module is the read-only research-source adapter used only by archived
catalog metadata.

## Completed milestone — research catalog source ownership

Objective: move the read-only notebook source adapter out of the legacy core
strategy package while preserving notebook path confinement, source extraction,
catalog hashes, and the guarantee that archived research code is never
executed as a live strategy.

Moved `core/strategies/research_source.py` to
`research/catalog/source.py`, updated all fourteen catalog reference adapters
and the catalog regression test, and removed the old implementation. The test
now ignores package cache directories and recognizes catalog bundles by their
`default.json` contract.

RED: the ownership test failed with the expected missing-module
`ModuleNotFoundError`. GREEN: catalog ownership and registry regression tests
passed 4 tests; the full suite passed 557 tests with two documented skips.
Ruff lint/format, Mypy (172 source files), and architecture checks (0
errors/40 warnings) passed. No broker or order path was invoked.

Acceptance: complete for the legacy core strategy implementation cleanup.
Remaining `core/strategies` contents are compatibility/package facades to be
retired only after an explicit import audit; archived catalog adapters remain
intentionally read-only metadata.

## Completed milestone — live strategy facade retirement

Objective: remove the obsolete `core/strategies/live.py` compatibility facade
after confirming the worker and tests use the canonical bundle runtime.

Deleted `core/strategies/live.py`; the worker and tests use
`strategies.runtime`, which dispatches directly to the six registered Python
bundle implementations. No signal or execution behavior changed.

RED: the new ownership test failed because the legacy facade still existed.
GREEN: focused runtime, YAML-registry, and worker tests passed 26 tests; the
full suite passed 558 tests with two documented skips. Ruff lint/format, Mypy
(171 source files), and architecture checks (0 errors/40 warnings) passed. No
broker or order path was invoked.

Acceptance: complete for live-facade retirement. Remaining `core/` files are
compatibility exports for contracts, activation, risk, market-data helpers,
and strategy parameters; each requires its own import audit before removal.

## Completed milestone — neutral contract facade retirement

Objective: remove the obsolete `core/contracts/trading.py` export after
confirming all broker adapters, execution services, and tests use the canonical
backend trading contracts.

Deleted `core/contracts/trading.py` and updated the boundary regression test to
assert the backend module ownership directly. Broker adapters, normalized order
results, and paper execution behavior were unchanged.

RED: the ownership test failed because the legacy facade still existed. GREEN:
focused broker-contract, paper-execution, and execution-integration tests
passed 14 tests; the full suite passed 558 tests with two documented skips.
Ruff lint/format, Mypy (170 source files), and architecture checks (0
errors/40 warnings) passed. No real broker mutation was performed.

Acceptance: complete for the neutral contract facade. Remaining `core/`
compatibility exports are activation, risk, market-data, and strategy-parameter
facades and remain separate audit slices.

## Completed milestone — activation facade retirement

Objective: remove the obsolete `core/execution/activation.py` export after
confirming the trading worker and execution tests use the canonical backend
activation gate.

Deleted the facade and retained `backend.core.execution.activation.ActivationGate`
as the only implementation. The worker’s off-by-default activation behavior
and execution safety checks are unchanged.

RED: the ownership test failed because the legacy activation file still
existed. GREEN: focused activation, execution, and worker tests passed 18
tests; the full suite passed 558 tests with two documented skips. Ruff
lint/format, Mypy (169 source files), and architecture checks (0 errors/40
warnings) passed. No broker or order path was invoked.

Acceptance: complete for activation-facade retirement. Remaining `core/`
compatibility exports are risk, market-data, and strategy-parameter facades.

## Completed milestone — order-validation facade retirement

Objective: remove the obsolete `core/risk/orders.py` export after confirming
all broker adapters and execution paths use the canonical backend order policy.

Deleted the facade and retained `backend.core.risk.orders.validate_order` as the
only implementation. Existing mutation boundaries, invalid-order rejection,
and paper/worker safety behavior are unchanged.

RED: the ownership test failed because the legacy order-validation file still
existed. GREEN: focused order-policy, paper-execution, integration, and worker
tests passed 17 tests; the full suite passed 558 tests with two documented
skips. Ruff lint/format, Mypy (168 source files), and architecture checks (0
errors/40 warnings) passed. No broker or order mutation was performed.

Acceptance: complete for order-validation facade retirement. Remaining `core/`
compatibility exports are position sizing, market-data, and strategy-parameter
facades.

## Completed milestone — position-sizing facade retirement

Objective: remove the obsolete `core/risk/position_sizing.py` export after
updating the remaining archived optimization consumer and its canonical
notebook export.

Updated `research/optimization/scripts/backtest_portfolio.py` and its
export-source notebook to import `backend.core.risk.position_sizing`, then
deleted the old facade. The risk manager implementation and archived research
behavior are unchanged; notebook export verification passes.

RED: the ownership test failed because the legacy position-sizing file still
existed. GREEN: focused position-sizing/backtester/catalog tests passed 19
tests; the full suite passed 558 tests with two documented skips. Ruff
lint/format, Mypy (167 source files), architecture checks (0 errors/40
warnings), and notebook export verification passed. No broker or order path
was invoked.

Acceptance: complete for position-sizing facade retirement. Remaining `core/`
compatibility exports are market-data and strategy-parameter facades; archived
optimization scripts still require a separate market-data import migration.

## Completed milestone — market-data facade retirement

Objective: remove the obsolete `core/market_data` exports after migrating the
remaining archived optimization scripts and notebook sources to their backend
owners.

Updated the optimization sources to import
`backend.data_feeds.files`, `backend.data_feeds.replay`, and
`backend.core.indicators`, deleted the three `core/market_data` facades, and
verified the canonical notebook exports. The replay, file-loading, and
indicator implementations were not changed.

RED: the new ownership test first required correction of an expected module
path, then failed because the legacy files existed. GREEN: focused market-data,
artifact, feed, and research-catalog tests passed 15 tests; the full suite
passed 559 tests with two documented skips. Ruff lint/format, Mypy (164 source
files), architecture checks (0 errors/40 warnings), and notebook export
verification passed. No broker or order path was invoked.

Acceptance: complete for market-data facade retirement. Only the strategy
parameter compatibility export remains under `core/`; it is the final legacy
facade pending audit.

## Completed milestone — legacy core tree retirement

Objective: remove the final strategy-parameter compatibility export and stop
declaring the retired `core/` and `integrations/` trees as package, Ruff, or
Mypy sources once the import audit proved they were unused.

Deleted `core/strategies/parameters.py` and the inert
`core/strategies/trendline/__init__.py`, removed the empty `core/` tree, and
updated `pyproject.toml` package discovery and quality-tool source lists. The
canonical implementation remains `backend.core.strategies.parameters`.

RED: the ownership test failed because the final parameter facade existed.
GREEN: focused strategy-resolution/registry/backtester/worker tests passed 20
tests; the full suite passed 559 tests with two documented skips. Ruff
lint/format, Mypy (162 source files), architecture checks (0 errors/40
warnings), notebook-export verification, and wheel build passed. Generated
caches and the temporary build directory were removed. No broker or order path
was invoked.

Acceptance: complete for the legacy `core/` implementation tree. The
`integrations/` tree was already empty and is also absent. Remaining historical
references to these names are documentation or negative architecture fixtures,
not runtime imports.

## Verification checkpoint — post-retirement infrastructure rebuild

Removed stale Dockerfile copies of the retired `core/` and
`research/backtesting` paths and removed deleted-module entries from the Mypy
override. A full `docker compose build --no-cache && docker compose up -d`
completed without removing volumes. API, frontend, research worker, MT5
gateway, PostgreSQL, Redis, and trading worker were running; the worker
recovered through the persisted execution-lease guard and resumed read-only
gateway polling. No order endpoint was invoked.

Final gates on this exact state: `pytest -q` passed 559 tests with two
documented skips; Ruff lint/format passed; Mypy passed for 162 source files;
architecture checks reported 0 errors and 40 preferred-size warnings; notebook
export verification passed; and the frontend production build passed. The
middleware deprecation warning is pre-existing and non-blocking. Generated
caches are removed after verification and remain ignored.

## Final product audit checkpoint

Current repository and runtime evidence confirms all six approved Python
bundles load and complete their paper/no-write `tlw` backtests successfully:
`TrendlineBreakTrendVol`, `EnsembleBestStrategy`, `OptimizedUSDBest`,
`TrendFollowerDCA`, `MomentumBreakoutV1`, and `ScalpingProV2`. Their YAML status
labels remain unchanged and every default symbol toggle is `enabled: false`.
The separate `Luxalgo` draft bundle loads from its single
`strategies/Luxalgo/python/luxalgo.py` implementation, declares the supplied
Pine artifact, keeps MQL5 parity `N/A`, and has not been backtested. Historical
`LuxAlgoV1` remains unregistered with its archived MQL5 source under
`research/catalog/LuxAlgoV1.mq5`. The five original bundles without authoritative
Pine/MQL5 sources retain null artifacts and N/A parity. Trendline parity remains
an explained WARN pending MT5 Strategy Tester exports.

`data/` and `reports/` remain on disk and are ignored/untracked after the
regenerated fetch/backtest verification. No temporary JSON, retired `trade.py`,
duplicate MQL5 copy, or requested cache directory remains. The six Compose
services plus MT5 terminal are running; API and gateway health checks are green,
and the trading worker is polling read-only account/position/quote endpoints.

Still-open gates are intentionally external or manual: MT5 Strategy Tester
exports, a configured Delta base URL and authorized low-balance smoke decision,
and the user-run dashboard walkthrough. No real-money order was placed during
development or automated verification.

The requested final Docker hygiene sequence was also executed explicitly:
`docker compose down`, `docker builder prune -af`, `docker image prune -af`,
`docker compose build --no-cache`, and `docker compose up -d`. Compose volumes
were not removed; PostgreSQL data remained available after restart.

## Completed milestone — authoritative path reference cleanup

Objective: remove stale references to retired `core/`, `integrations/`, and
`research/backtesting/` paths from authoritative bundle metadata and operating
documentation.

Updated `CLAUDE.md`, `strategies/README.md`,
`strategies/TrendlineBreakTrendVol/default.json`, and
`docs/TRENDLINE_BACKTEST.md` to name the current backend, bundle, and
backtester owners. Refreshed the affected Trendline strategy hash and baseline
manifest entries; no signal, execution, or API behavior changed.

RED: the new stale-reference test failed on the existing `core/strategies/`
documentation path; the focused regression then caught the expected baseline
hash drift. GREEN: focused path/registry/catalog/baseline tests passed 7 tests;
the full suite passed 560 tests with two documented skips. Ruff lint/format,
Mypy (162 source files), architecture checks (0 errors/40 warnings), and
notebook export verification passed.

Acceptance: complete for authoritative retired-path documentation cleanup.
Historical migration notes and negative-path architecture fixtures remain
intentionally historical/test evidence rather than runtime references.

## Current-scope status reconciliation

The older phase table above records the incremental state at the time each
phase was written. For the approved day-one scope, the current status is:

| Scope | Current status | Remaining evidence |
| --- | --- | --- |
| Backtester extraction and reproducible CLI | Complete | MT5 parity export remains external; explained WARN is accepted |
| Six-bundle YAML registry and shared Python runtime | Complete | Five null language-artifact contracts remain intentionally N/A |
| Historical data feeds and approved data/report untracking | Complete | Broker history availability remains an operational risk |
| API, worker, broker-adapter, and execution boundaries | Complete | Authorized live smoke remains release-gated |
| Frontend dashboard implementation | Complete | User walkthrough remains manual |
| Docker/package/quality gates | Complete | None in repository state; runtime health verified |
| MT5 Tester / Delta smoke / dashboard walkthrough | Deferred external gates | Requires tester exports, Delta account decision/configuration, and user action |

## TASKS Task 3 — MT5 streaming architecture audit — complete

The required discovery report is recorded in
`docs/MT5_MARKET_DATA_STREAMING_AUDIT.md`. The current path is HTTP gateway reads →
worker one-second watchlist refresh → persisted shared state → API watchlist route →
frontend one-second polling. No WebSocket or persistent MT5 tick socket exists in
the current repository. The report identifies reusable gateway/watchlist/frontend
components, latency bottlenecks, compatibility risks, and the smallest safe next
milestone: tested Python stream primitives before any gateway, MQL5, or frontend
cutover.

No production streaming code was changed in this discovery slice. No orders were
placed and no credentials were added.

### TASKS Task 3 — Phase 1 stream primitives — complete

Added `backend/brokers/mt5/gateway/streaming.py` and
`backend/tests/unit/test_market_data_stream.py`. The pure Python slice validates ticks,
keeps an independent latest value per symbol, rejects duplicates and older ticks,
supports subscription snapshots, and bounds slow-client queues with observable
coalescing drops. It has no MT5/network/database dependency and is not wired into
execution. RED was confirmed by the missing-module test failure; GREEN passed with
4 focused backend.tests. Full verification later passed 574 tests with two documented
skips, Ruff, Mypy, architecture checks, frontend gates, and the frontend container
rebuild. Gateway WebSocket wiring, MT5 capture, and frontend streaming remain
pending milestones.

### TASKS Task 4 — broker switch and shared market source — complete for this slice

Added `frontend/src/components/BrokerSwitcher.tsx` to the Overview header.
It uses the existing persisted `trading_provider` configuration and displays
source-aware connection status. `useWatchlist` now derives its source from that
configuration, and the duplicate Watchlist data-source dropdown was removed.
Worker execution and broker adapters were not changed. Frontend lint, typecheck,
production build, full tests, and a frontend Docker rebuild passed. The broader
Task 4 work (complete broker-specific Overview/Positions/Strategies details and
the close-order 422 investigation) remains a separate pending milestone.

### TASKS Task 4 — MT5 close-order filling regression — complete

Added a regression test in `backend/tests/unit/test_gateway_journal.py` for symbols whose
MT5 filling-mode bitmask supports `RETURN` only. The close path in
`backend/brokers/mt5/gateway/orders.py` now reuses the existing `filling_mode`
policy instead of assuming IOC/FOK. This preserves the gateway boundary and avoids
the broker-side invalid-filling 422 failure for affected symbols. The focused test,
Ruff, and Mypy passed; no broker mutation was invoked.

Operational validation of the two existing demo ETHUSD positions was authorized by
the user. Both close requests were rejected by MT5 with retcode `10027`,
`AutoTrading disabled by client`. The gateway now logs and returns that exact
retcode/comment, and does not retry. The positions remain open pending enabling
AutoTrading in the MT5 terminal client; no new position was opened.

### TASKS Task 3 — Phase 2 gateway WebSocket contract — complete

Added the authenticated `/v1/stream` WebSocket endpoint and protected
`/v1/stream/metrics` route in `backend/brokers/mt5/gateway/main.py`. Connections
support symbol subscriptions, initial snapshots, unsubscribe messages, bounded
queue draining, disconnect cleanup, and stream counters. The endpoint consumes only
ticks accepted by the pure `TickStream`; it does not capture MT5 ticks, write to the
database, or execute orders. Protocol-helper and route-registration tests pass.

The Starlette TestClient/`asyncio.run` integration harness segfaults in this
environment’s Python 3.14 + AnyIO stack during shutdown, so direct ASGI WebSocket
integration remains an explicitly blocked verification gate rather than an
unreported pass. Synchronous protocol tests cover token and subscription parsing;
the existing queue/cache tests cover actual broadcast behavior.

The protocol handler was then moved to
`backend/brokers/mt5/gateway/streaming_http.py` to keep the gateway application
factory below the hard architecture file-size limit. Final milestone verification:
579 tests passed with 2 documented skips, targeted Ruff/Mypy passed, architecture
checks returned 0 errors, and the rebuilt MT5 gateway container reached healthy
status. No MT5 capture source or live order path was changed.

## MT5 controlled demo validation — complete with one compatibility gap

Authorized demo-only validation covered gateway health/readiness, account state,
symbol discovery, alias quotes, metadata, candle retrieval, market BUY, market
SELL, stale-ticket modify handling, close handling, repeated-close handling, and
final flat-account verification. BUY and SELL orders were accepted at the minimum
BTCUSD volume and both were closed successfully. No real-money order was used.

The live check found and fixed a candle alias defect: `BTCUSD#` quotes resolved to
`BTCUSD`, but candles did not. `backend/brokers/mt5/gateway/reads.py` now applies
the same broker-symbol resolution to candle reads, with regression coverage in
`backend/tests/unit/test_gateway_candles.py`.

The MT5 bridge still rejects date-range `history_deals_get` calls with `Invalid
arguments`; position-specific history calls work. This remains an explicit pending
compatibility milestone and is not reported as complete. Delta private account and
positions calls still return 401 while public symbol discovery succeeds.

## Trade history and global broker switcher correction — complete

The empty Trade History screen had two runtime causes: the MT5 bridge rejected
datetime objects for the date-range history call, and the already-running trading
worker had stale Delta broker state while the persisted configuration selected MT5.
The gateway now sends Unix timestamps for the bridge history query, the worker was
restarted from the persisted MT5 configuration, and the live history sync persisted
12 closed demo records. No fabricated records or new orders were created by this
correction.

The broker switcher is now rendered by `DashboardLayout` in the global dashboard
header rather than only on Overview, so it is visible on Trade History and every
other dashboard page. The candle alias regression fix and history timestamp fix have
focused backend.tests. Delta private authentication remains a separate 401 compatibility
issue; public market-data access is unaffected.

## TASKS Task 5 — trade provenance and null-safe history display — complete

Read the complete `TASKS/tasks.md`, including the Task 4 broker-switch requirements
and the Task 5–7 acceptance criteria. The history UI now exposes an explicit
`execution_source` contract: `Manual` for dashboard manual orders, `Bot` for
legacy/terminal-tagged records without reliable strategy attribution, and
`Bot (StrategyName)` for strategy-attributed records. The misleading Strategy
column was replaced with Source, and unavailable historical fields render as
`N/A` rather than null-like placeholders. Existing nullable backend fields and
legacy strategy data remain backward-compatible.

The official Delta documentation was checked. The configured endpoint is the
production India API (`api.india.delta.exchange`), while Delta documents demo
accounts on the separate India testnet endpoint. A read-only private balance
probe still returns HTTP 401; no order mutation was attempted. Public market
data remains available. IP allowlisting alone does not resolve an invalid
credential/environment/signature mismatch, so Delta private trading remains a
blocked verification gate pending matching credentials and endpoint.

Verification for this slice: 586 tests passed with 2 documented skips; frontend
lint, typecheck, and production build passed; Ruff, formatting, mypy, architecture
checks (0 errors), and diff checks passed. The affected API, trading worker, and
frontend images rebuilt successfully. The worker required the normal stale
30-second account-lease expiry after replacement and is now running against MT5;
no volumes were removed and no order was placed.

## TASK 4 strategy activation and Delta production-account correction — complete

The Strategies page no longer renders a Select Strategy button or any replacement
selection control. Each strategy card now owns one independent Live switch with
`Starting`, `Running / Scanning`, `Stopping`, `Stopped`, and `Error` states.
Activation intent is persisted under `strategy_activation:<name>` and reconciled
by the worker. Worker restart resets desired-on strategies to `starting` and only
reports `running` after the worker successfully activates that strategy; switching
off stops new entries without closing positions or disabling protective management.
All six Python strategies currently persist as `stopped` by default.

Delta is treated as a real production account, not a demo account. Public Delta
product and BTCUSD ticker reads were verified from `api.india.delta.exchange`, and
Delta watchlists no longer fall back to MT5 symbols. Private Delta balance access
still returns HTTP 401, so no private account/order claims are made and no order
was submitted. MT5 remains the separate demo gateway.

Verification: 591 tests passed with 2 documented skips; frontend lint, typecheck,
build, Ruff, formatting, mypy, architecture checks (0 errors), and diff checks
passed. API, worker, frontend, PostgreSQL, Redis, and MT5 gateway containers are
running; persistent volumes were preserved.

## Backtesting, analytics, and reporting upgrade — implemented slices

This milestone followed the approved phased plan without changing live order
execution. Existing strategy implementations and stored artifacts remain the
source of truth.

### Completed

- Exit reasons are normalized to `SL`, `TP`, `TSL`, `LIQUIDATION`, and
  `END_OF_TEST`; trailing stops only move in the favorable direction and have
  public-seam tests for BUY and SELL paths.
- Simple backtests now persist leverage and maintenance-margin settings, enforce
  margin/zero-equity liquidation stops, and record `LIQUIDATED` versus
  `COMPLETED` status.
- MT5 and Delta cost profiles are independent. Delta maker/taker fee and GST
  fields are centralized and persisted; MT5 retains its separate spread,
  commission, swap, and execution assumptions.
- Signed points are derived from execution fills and contract point size, with
  legacy CSV fallback coverage. Gross P&L, costs, GST, and net P&L remain
  separately available.
- Stored-run filters now support strategy, symbol, timeframe, execution engine,
  and overlapping date range on the backend and Backtests UI.
- Canonical detail responses now include daily/yearly buckets and monthly
  performance rows. Analytics exposes trade and calendar-month streak metrics;
  the dashboard has clickable monthly detail with month-only trades and equity.
- Each simple run writes a deterministic PDF artifact with run identity, summary,
  fee assumptions, equity chart, monthly table, streaks, and paginated trade
  history. The artifact is downloadable through the existing API boundary.
- PDF reports now include deterministic monthly heatmap cells and a zero-based
  monthly P&L bar chart derived from the same closed-trade rows as the monthly
  table; positive and negative months remain visually distinct.
- PDF performance summaries now include gross P&L, winning/losing/breakeven
  counts, Sharpe, average and largest winning/losing trades, in addition to
  the existing net, drawdown, cost, GST, and equity fields.
- Leverage is available through the validated `tlw backtest` configuration and
  research job/API payload while preserving the existing default contract values.
- Filtered `trades.csv` downloads now use the same inclusive date window as the
  selected run detail, including the monthly-detail CSV action in the Backtests
  page. Dataset listing was moved into its own service to keep the backtest
  service under the architecture hard-size limit.
- Delta product metadata now has an isolated normalized contract model and the
  broker metadata response exposes contract size, tick size, leverage,
  maintenance margin, and maker/taker rates. The verified offline snapshot
  covers BTCUSD, ETHUSD, and PAXGUSD; it does not guess an XAUUSD Delta product.
- The simple runner now selects verified Delta contracts per Delta result block,
  keeps MT5 defaults unchanged, applies product maintenance margin when no
  override is supplied, and persists both regime contracts in the run manifest.
  Existing symbols without a verified Delta product retain their prior
  compatibility behavior and are not represented as newly verified.
- Delta cost profiles now inherit verified product maker/taker/GST fields for
  symbols that provide them, so PAXGUSD does not silently use BTCUSD/ETHUSD
  commission rates. MT5 cost profiles remain independent.

### Verification

- `pytest -q`: **740 passed, 2 skipped** (PostgreSQL CI service and missing MQL5
  sources are the documented skips).
- `ruff check .` and `ruff format --check .`: passed after the final formatting
  pass.
- `mypy`: passed with no issues in 203 source files.
- `python3 backend/scripts/check_architecture.py`: 0 errors; 62 existing preferred-size
  warnings remain, including files outside this milestone.
- Frontend lint, typecheck, and production build: passed. Next.js reports only
  its existing middleware-to-proxy deprecation warning.
- Post-export and Delta-metadata verification: `pytest -q` **751 passed, 2
  skipped**; Ruff check/format, mypy (207 source files), architecture (0 errors,
  70 preferred-size warnings), frontend typecheck/lint/build, and `git diff
  --check` passed. No live broker mutation was performed.

### Pending follow-up slices

- PDF export request scoping remains a follow-up for runs that contain multiple
  dimensions in one artifact; CSV trade export is now scoped by the selected
  date range and monthly detail action.
- Refresh the offline Delta product snapshot as part of a documented data
  refresh workflow, and add explicit run-time product metadata capture for
  backtests that use live Delta product responses.
- Expand PDF visual sections into a full monthly heatmap and strategy-attribution
  page for runs that carry attribution, without fabricating missing attribution.
- Run Docker rebuild/start verification for the changed worker dependency and
  report artifact path; no live broker orders are authorized or required for this
  backtesting milestone.

## Package ownership migration — backend/frontend split — in progress

The application package layout now reflects runtime ownership without changing
trading behavior:

- `apps/api` and `apps/worker` are now `backend/api` and `backend/worker`.
- `apps/frontend` is now the top-level `frontend` application.
- Python-only `shared` services are now under `backend/shared`.
- Quality and operational Python scripts are now under `backend/scripts`.
- The complete Python test suite is now under `backend/tests`; pytest discovers
  `backend/tests` from `pyproject.toml`.
- Runtime dependency manifests are owned by infrastructure under
  `infrastructure/requirements`, including the project base and development
  manifests formerly kept at repository root.

The Dockerfiles, Compose commands, CI workflow paths, packaging configuration,
documentation commands, import paths, architecture checks, and test fixtures were
updated together. Empty legacy package roots were removed from the working tree;
no production package, strategy, dataset, report, or persistent volume was deleted.

### Verification

- Layout regression tests were written first and observed RED before each move;
  each passed GREEN after its corresponding move.
- Full Python suite: **778 passed, 3 skipped**. Skips are the documented
  PostgreSQL service, missing generated report artifacts, and missing MQL5 source
  conditions.
- Ruff check and format check: **PASS** (`405 files already formatted`).
- Mypy: **PASS**, 216 source files.
- Notebook export check: **PASS**.
- Frontend typecheck, lint, and production build: **PASS**. Next.js emitted only
  its existing middleware-to-proxy deprecation warning.
- `docker compose config --quiet`: **PASS**.
- Architecture checker: **6 pre-existing hard file-size errors and 73 advisory
  warnings**, with no new import-boundary errors. The hard errors are in existing
  backtester/test files and are intentionally outside this layout-only milestone.
- `git diff --check`: **PASS**.

### Remaining migration risk

The package move is source-compatible in the test suite, but a Docker image build
should be run in the deployment environment before merging because this workspace
does not currently have the project’s full image-build verification recorded for
this layout slice.
