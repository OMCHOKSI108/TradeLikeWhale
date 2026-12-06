# Security and operations

Never commit `.env`, private keys, terminal profiles, runtime databases, model secrets,
or real account credentials. Frontend variables must contain public configuration only.
JWT signing secrets and broker tokens require independent random values.

This application currently treats authenticated users as operators of one configured
trading account. It is not a multi-tenant brokerage service. Do not expose it to users
who should not control that account. Production JWT secrets require 32+ characters.

Keep PostgreSQL, Redis, and the terminal gateway private. Use HTTPS for the public API
and frontend. Restrict CORS to the actual frontend origin. Broker mutations require
worker activation, deployment permission, and gateway authorization. API processes do
not contact MT5. Tests never receive live credentials or execute terminal diagnostics.

Unknown order outcomes require reconciliation; retries must not assume a timeout means
rejection. Preserve the PostgreSQL records and gateway journal together during backups.

The pre-refactor repository tracked a private-key file and included credential literals
in a historical example notebook. The current tree removes/redacts those materials, but
historical Git objects may still contain them. Rotate any still-active credentials with
their provider. This refactor does not revoke cloud keys or rewrite repository history.

Dependency and image vulnerability scans are CI gates, not guarantees of safety. Review
findings, test restores, and validate the terminal path on a demo account before any
operator-approved live deployment.
