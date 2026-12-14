# Live smoke tests

This directory is reserved for explicitly authorized MT5-demo and Delta-small-account
smoke backend.tests. It is never part of automated order execution.

Before adding broker calls, the runner must require all of:

- an explicit `--live` flag, represented by `LIVE_SMOKE=true`;
- `LIVE_TRADING_ALLOWED=true` on the broker/gateway host; and
- an account balance at or below `LIVE_SMOKE_MAX_BALANCE`.

The gate and broker-neutral lifecycle are covered by
`backend/tests/unit/test_live_smoke_gate.py` and `backend/tests/unit/test_live_smoke_runner.py`.
The runner verifies account identity, symbol availability, broker limits,
submit/reconciliation, position visibility, SL/TP modification, close, and
post-close reconciliation. Unknown outcomes fail closed and are never retried.
No real-broker smoke test is run in CI or by the normal test command.
