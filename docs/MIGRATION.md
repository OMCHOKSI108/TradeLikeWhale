# Incremental migration

Baseline: research commit `798a1948a2c98dc024bdef9e6a8f49d65d7aadab`.

## Phase 1: offline foundation

- Capture ensemble boundary behavior, indicator warmup, input immutability, API route
  parity, and all five strategy presets without loading a broker application.
- Add validated settings and explicit activation contracts for the future worker.
- Restrict pytest discovery to tests/. Never collect scripts/test_order.py.
- Enforce dependency boundaries for new modules and record existing size/import debt.
- Introduce offline Python CI. Full application checks follow as components migrate.
- Remove API startup activation and share the existing trader between control and
  strategy endpoints. This is a transitional fix before worker extraction.

Validation: 45 offline tests pass; Ruff format/lint, strict Mypy for new modules,
and architecture checks pass. Existing size warnings remain explicitly baselined.
The first terminal commit contains exactly 20 paths. GitHub push failed because
this execution environment could not resolve github.com.

## Remaining phases

1. Extract broker connectivity behind interfaces; implement and test paper execution.
2. Consolidate API and persistence, preserving all distinct server/ behavior and routes.
3. Extract worker execution, monitoring, account lease, commands, and reconciliation.
4. Consolidate strategies and research engines. Move notebooks without executing them.
5. Replace Docker configuration with six services, migrations, and healthy paper startup.
6. Move and modernize the single frontend, retaining all existing dashboard operations.
7. Complete frontend, dependency, container-security, and deployment CI.

Each phase requires tests before its implementation and a change/validation report.
Do not announce the system as production-ready until runtime and deployment checks pass.
No phase may execute real orders. Use fake brokers, fixtures, or paper replay.

## Known debt

- Two diverged backend implementations remain pending consolidation. Each now shares
  one trader instance between API and strategy routes.
- API startup has been made inert; legacy strategy activation still starts the trader.
- Existing native SDK imports prevent normal Ubuntu API startup.
- Docker mixes research dependencies with API dependencies and uses Node 18 for Next 16.
- Existing compose references missing SQL and Nginx files.
- Live signal and historical backtest implementations are not identical.
- Default report responses can present fixed historical numbers as recommendations.
- A tracked private-key file must be removed from the current tree; an active key
  requires replacement. Removing the file does not erase historical disclosure.
- LuxAlgo Trendlines with Breaks source was not found in searchable code/notebook cells.
  Preserve any supplied original, settings, provenance, and repainting semantics.

## Git workflow

The user authorizes terminal commits and pushes in batches of at most 20 changed paths.
Run applicable tests before committing. Never stage credentials, runtime databases,
generated model artifacts, or unrelated changes. Attempt each push and report failures.
Moving large directories may require several staged batches; validate the complete
working tree, and avoid claiming an intermediate batch is independently deployable.

