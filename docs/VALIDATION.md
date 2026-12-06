# Final local validation

Validation date: 6 December 2026. No real trades or terminal connections were made.

| Check | Result |
| --- | --- |
| Pytest | 204 passed, 1 skipped; dedicated PostgreSQL test requires CI service |
| Original ensemble behavior | 128 recorded signal outputs match regression fixtures |
| Ruff formatting and lint | Passed, 106 files formatted consistently |
| Mypy | Passed, 79 source files |
| Architecture and source size | 0 errors; 16 files exceed the preferred 150 lines, none exceed the 200-line hard limit outside verified generated exports |
| Canonical notebook exports | Passed |
| Git whitespace checks | Passed |
| Docker Compose configuration | Passed |
| Frontend ESLint with locally available compatible tooling | Passed with no reported lint findings; not the exact locked dependency installation |

The local Python 3.14 host has an asyncio/thread bridge issue. The test run disabled
the optional C asyncio accelerator and used an inline AnyIO thread adapter. This run
validates application behavior, not thread concurrency. CI runs ordinary Pytest on
Python 3.12 and includes PostgreSQL queue-locking checks.

## Outstanding environment validation

- Exact frontend `npm ci`, TypeScript checking, and production build: dependency
  downloads failed with npm registry DNS errors; the offline cache was incomplete.
- Docker image builds and stack startup: local Docker socket access was denied.
- Dependency, secret, and container security scanners: configured in GitHub Actions;
  a successful CI result has not yet been observed.
- Responsive browser rendering and Vercel deployment: require the installed frontend.
  Configure the Vercel project root as `apps/frontend`.
- Native Windows MT5 connectivity and demo execution: not tested against a terminal.
  Gateway unit tests use a fake terminal. Paper mode remains the default.
- Optional ML training: not executed. Research training is separate from worker signals.

These checks must pass before treating the platform as deployment-validated. The
refactor is not a certification of live trading readiness or strategy performance.

## Preserved research and security follow-up

The exact LuxAlgo Trendlines with Breaks implementation was not found, so no substitute
algorithm was invented. Original notebooks, book notes, and available strategies remain.
Previously tracked credentials and private-key files were removed from the current
tree; their owner must rotate any still-active credentials because Git history retains
earlier versions. A legacy local database is preserved only in ignored storage.
