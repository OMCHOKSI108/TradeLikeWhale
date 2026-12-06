# Quality rules

## File size

Ordinary handwritten Python, TypeScript, JavaScript, and CSS files prefer at most
150 physical lines. 151-200 lines produce a warning; more than 200 fail validation.
Split by responsibility rather than compressing statements to hide complexity.

`architecture-baseline.json` records exact existing files above 200 lines and their
current sizes. Their sizes may not increase. This is temporary migration debt, not
a permanent exemption. Remove each entry once its module is migrated.
Changes to the baseline require review and must never increase a recorded allowance.

Notebooks, Markdown, JSON, lockfiles, and generated reports are not ordinary source.
Future generated source and schema migrations need exact documented exemptions; do
not blanket-exempt directories that also contain handwritten application code.

## Automated checks

Phase 1 CI runs Ruff formatting/linting, strict Mypy for new application-independent
modules, offline Pytest regression/unit tests, and architecture checks.
Ruff's initial include list deliberately covers migrated code and tests only.
Legacy modules will enter lint/type-check scope as each is migrated; passing the
foundation CI does not establish that the full existing application passes quality.

Final CI must additionally run ESLint, TypeScript, frontend build and UI tests,
dependency audits, secret/container scans, Compose validation, image builds, and
paper-only startup tests. Deployment is separate from merge and never activates trading.

## Testing and security

Tests live only in tests/. Existing scripts named test*.py are manual diagnostics,
some of which place orders. CI never receives broker credentials or network access
to a live gateway. Tests must inject brokers rather than import terminal adapters.
Never expose secrets through object representations, logs, frontend builds, or fixtures.
Authentication, order ownership, risk limits, startup behavior, replay consistency,
unknown order outcomes, and duplicate delivery require behavioral tests.

## Naming and presentation

Use TradeLikeWhale consistently. Python modules use snake_case; strategy identifiers
are stable versioned IDs with explicit aliases for existing names. Keep one Next.js
frontend and one public FastAPI API. All dashboard views share layout and theme tokens.
Describe measured historical results as historical, not guaranteed or expected profits.

