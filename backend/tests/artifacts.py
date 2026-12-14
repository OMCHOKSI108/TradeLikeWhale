"""Skip guards for historical artifacts that are intentionally untracked.

`data/` and `reports/` are generated/downloadable artifacts (see
`docs/V2_MIGRATION_TRACKER.md`). Tests that assert on real market history or
stored backtest reports must skip on a clean checkout instead of failing.
"""

from pathlib import Path

import pytest


def missing_artifacts(paths: list[str] | tuple[str, ...]) -> list[str]:
    """Return the requested paths that are not present in this checkout."""
    return [name for name in paths if not Path(name).is_file()]


def skip_without(*paths: str):
    """Build a skipif mark for tests or modules that need generated artifacts."""
    missing = missing_artifacts(paths)
    reason = "untracked historical artifacts missing: " + ", ".join(missing)
    return pytest.mark.skipif(bool(missing), reason=reason)


def requires_artifacts(*paths: str):
    """Skip the decorated test when any generated artifact is absent."""
    return skip_without(*paths)
