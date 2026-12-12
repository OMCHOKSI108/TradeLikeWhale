"""Provenance helpers for a simple backtest run.

Every number in a report must be reproducible from the manifest: the exact
input file, the effective parameters, and the source that produced them.  The
run identifier is a hash of those inputs, not a timestamp, so re-running the
same data and code lands in the same directory.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

CODE_ROOTS = ("backtester/simple", "strategies/TrendlineBreakTrendVol/python")
ENGINE_VERSION = "simple-v1"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def code_hash(root: Path | None = None) -> str:
    """Hash every source file the run depends on, in stable path order."""
    base = root or repo_root()
    digest = hashlib.sha256()
    for relative in CODE_ROOTS:
        for path in sorted((base / relative).rglob("*.py")):
            digest.update(path.relative_to(base).as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
    return "sha256:" + digest.hexdigest()


def git_commit(root: Path | None = None) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root or repo_root(),
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


def git_dirty(root: Path | None = None) -> bool | None:
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root or repo_root(),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return bool(result.stdout.strip())


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def make_run_id(fingerprint: dict[str, Any]) -> str:
    """Deterministic id: same data + parameters + code -> same directory."""
    return hashlib.sha256(canonical_json(fingerprint).encode()).hexdigest()[:12]


def manifest(
    *,
    request: Any,
    series: Any,
    parameters: dict[str, Any],
    contract: Any,
    regimes: Sequence[Any],
    split: str | None,
    run_id: str,
) -> dict[str, Any]:
    """The full record written beside a run's trades and report."""
    return {
        "engine": ENGINE_VERSION,
        "run_id": run_id,
        "strategy": request.strategy,
        "symbol": series.symbol,
        "timeframe": series.timeframe,
        "data": series.meta(),
        "rows_used": series.rows,
        "parameters": parameters,
        "sizing": {
            "mode": request.sizing,
            "lot": request.lot,
            "risk_percent": request.risk_percent,
            "initial_balance": request.initial_balance,
        },
        "contract": {
            "size": contract.size,
            "point": contract.point,
            "lot_min": contract.lot_min,
            "lot_step": contract.lot_step,
            "lot_max": contract.lot_max,
            "leverage": contract.leverage,
        },
        "fee_regimes": [
            {
                "key": regime.key,
                "label": regime.label,
                "profile": regime.profile,
                "costs": regime.meta(),
            }
            for regime in regimes
        ],
        "split": split,
        "code_hash": code_hash(),
        "git_commit": git_commit(),
        "git_dirty": git_dirty(),
    }


__all__ = [
    "ENGINE_VERSION",
    "canonical_json",
    "code_hash",
    "git_commit",
    "git_dirty",
    "make_run_id",
    "manifest",
    "repo_root",
]
