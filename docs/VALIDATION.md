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
| Frontend install, TypeScript, ESLint, production build | Passed with the updated lockfile and Next.js 16.5.0 |
| npm dependency audit | Zero vulnerabilities after lockfile refresh |
| Bandit | No medium/high findings |
| Gitleaks | No secrets found |
| GitHub Python 3.12 + PostgreSQL job on initial refactor | 205 tests passed |

The local Python 3.14 host has an asyncio/thread bridge issue. The test run disabled
the optional C asyncio accelerator and used an inline AnyIO thread adapter. This run
validates application behavior, not thread concurrency. CI runs ordinary Pytest on
Python 3.12 and includes PostgreSQL queue-locking checks.

## Outstanding environment validation

- Docker image builds and stack startup: local Docker socket access was denied.
- Patched Python dependency audit and container security checks require a successful
  result on the follow-up CI run. PyJWT and python-multipart were upgraded to the
  fixed versions reported by the initial scans; the backend image now applies OS updates.
- Responsive browser rendering and Vercel deployment: not yet verified.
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

## CI failure corrections

The initial CI run exposed missing dashboard configuration types, asynchronous
notification data narrowing, and an unknown-value spread in API request options.
These are corrected. Updated Recharts tooltip callbacks accept its supported value
types. Next.js and matching lint configuration were upgraded within version 16;
the lockfile refresh removes the reported npm vulnerabilities. Security scans remain
blocking and subsequent independent scans still run after an earlier scanner fails.
