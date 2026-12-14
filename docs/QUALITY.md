# Quality rules

Handwritten source prefers 150 physical lines and has a hard limit of 200. This applies
to Python, TypeScript, JavaScript, and CSS throughout the repository. Oversized source
is split by responsibility. There is no legacy size budget for application code.

## Generated research exports

Original oversized research scripts are preserved as canonical notebooks under
`research/notebooks/export_sources/`. Their Python exports remain available at the
module paths needed by existing experiments. They are generated compatibility outputs,
not separately maintained strategy implementations.

`research/notebooks/exports.json` lists each exact notebook/export pair. Only research
and manual terminal diagnostic paths can be exported. The architecture checker verifies
that every exempted Python file exactly matches its canonical notebook. Generated
exports are exempt from source-size and application lint rules; the notebook is the
source of truth. Edit the notebook and run:

```bash
python backend/scripts/export_notebooks.py
python backend/scripts/export_notebooks.py --check
```

New generated source or migrations require explicit, reviewed exemptions. No entire
application directory may be exempted. Notebook JSON, lockfiles, data, and reports are
not ordinary source files. Original experiment notebooks remain research artifacts.

## Checks

- Ruff formats and lints application code, shared modules, tests, and quality scripts.
- Mypy checks the API, workers, core, shared modules, paper broker, and gateway client.
  Domain contracts and validation modules require typed definitions and calls.
- Pytest discovers only `backend/tests/`; manual broker diagnostics are never collected.
- ESLint, TypeScript, and a production build validate the single frontend.
- Architecture checks enforce boundaries, a single runtime, sizes, and generated exports.
- Dependency audits, Bandit, Gitleaks, and Trivy run in GitHub Actions.
- Docker CI builds the stack and checks paper-only HTTP startup.

No CI job receives terminal credentials. Windows gateway tests inject a fake terminal.
The PostgreSQL CI database is disposable and uses test-only credentials.

## Dependencies and validation limits

Runtime dependencies are separated into API, worker, research, optional ML, and Windows
SDK sets. Frontend dependencies are tracked by the npm lockfile. Network-dependent
installs, vulnerability scans, real container startup, browser rendering, optional ML
training, and broker connectivity must be reported as unverified when unavailable.
Passing a source checker must never be presented as successful deployment validation.
