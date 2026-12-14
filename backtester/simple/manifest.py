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

CODE_ROOTS = ("backtester/simple",)
CODE_FILES = (
    "backend/core/strategies/parameters.py",
    "strategies/adapters.py",
    "strategies/registry.py",
    "strategies/runtime.py",
)
ENGINE_VERSION = "simple-v1"


def contract_payload(contract: Any) -> dict[str, Any]:
    return {
        "size": contract.size,
        "point": contract.point,
        "lot_min": contract.lot_min,
        "lot_step": contract.lot_step,
        "lot_max": contract.lot_max,
        "leverage": contract.leverage,
        "quote_is_jpy": contract.quote_is_jpy,
        "maintenance_margin_rate": contract.maintenance_margin_rate,
        "maker_fee_rate": contract.maker_fee_rate,
        "taker_fee_rate": contract.taker_fee_rate,
        "gst_rate": contract.gst_rate,
    }


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def pine_source(strategy: str | None) -> dict[str, str] | None:
    """Return the bundle-declared Pine source and its content hash."""
    if not strategy:
        return None
    try:
        from strategies.registry import spec

        reference = spec(strategy).get("artifacts", {}).get("pinescript")
    except (ImportError, KeyError, TypeError, ValueError):
        return None
    if not reference:
        return None
    path = repo_root() / "strategies" / strategy / reference
    if not path.is_file():
        return None
    return {
        "path": path.relative_to(repo_root()).as_posix(),
        "sha256": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _code_roots(strategy: str | None) -> list[str]:
    roots = [*CODE_ROOTS, "backend/core/indicators"]
    if strategy is None:
        roots.append("strategies/TrendlineBreakTrendVol/python")
    else:
        roots.append(f"strategies/{strategy}/python")
        if strategy != "TrendlineBreakTrendVol":
            # The shared ensemble bundles delegate to this canonical module.
            roots.append("strategies/EnsembleBestStrategy/python")
    return list(dict.fromkeys(roots))


def code_hash(root: Path | None = None, strategy: str | None = None) -> str:
    """Hash every source file the run depends on, in stable path order."""
    base = root or repo_root()
    digest = hashlib.sha256()
    for relative in _code_roots(strategy):
        folder = base / relative
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            digest.update(path.relative_to(base).as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
    for relative in CODE_FILES:
        path = base / relative
        if path.is_file():
            digest.update(relative.encode())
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
    contracts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The full record written beside a run's trades and report."""
    source = pine_source(request.strategy)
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
            "max_loss_per_trade": request.max_loss_per_trade,
            "initial_balance": request.initial_balance,
            "maintenance_margin_rate": request.maintenance_margin_rate,
        },
        "broker": getattr(request, "broker", "both"),
        "contract": contract_payload(contract),
        "contracts": {name: contract_payload(value) for name, value in (contracts or {}).items()},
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
        "code_hash": code_hash(strategy=getattr(request, "strategy", None)),
        "pine_source": source,
        "git_commit": git_commit(),
        "git_dirty": git_dirty(),
    }


__all__ = [
    "ENGINE_VERSION",
    "canonical_json",
    "code_hash",
    "contract_payload",
    "git_commit",
    "git_dirty",
    "make_run_id",
    "manifest",
    "pine_source",
    "repo_root",
]
