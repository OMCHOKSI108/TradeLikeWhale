"""Create and verify the immutable Phase 0 repository baseline."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = 1
CONTRACT_FILES = {
    "api_routes_fixture": "backend/tests/fixtures/api_routes.json",
    "strategy_hash_fixture": "backend/tests/fixtures/strategy_hashes.json",
    "signal_fixture": "backend/tests/fixtures/ensemble_signals.json",
}

# This legacy misspelled parameter snapshot was intentionally retired when its
# values moved into the canonical Ensemble YAML overrides. It must not be
# reintroduced into a regenerated baseline manifest.
RETIRED_FILES = {"reports/startegy.json"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tracked_files(root: Path, prefix: str) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--", prefix],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return [path for path in result.stdout.splitlines() if path]


def _file_hashes(root: Path, paths: list[str]) -> dict[str, str]:
    return {path: sha256_file(root / path) for path in paths}


def _implementation_path(path: Path) -> Path:
    """Resolve the implementation declared by the bundle, including draft bundles."""
    yaml_path = path / "strategy.yaml"
    if yaml_path.is_file():
        document = yaml.safe_load(yaml_path.read_text()) or {}
        implementation = document.get("implementation")
        if isinstance(implementation, str) and implementation:
            return path / implementation
    return path / "python/strategy_v1.py"


def build_manifest(root: Path, baseline_commit: str) -> dict[str, Any]:
    strategy_paths = sorted(
        path for path in (root / "strategies").iterdir() if (path / "default.json").is_file()
    )
    strategies = {}
    for path in strategy_paths:
        implementation = _implementation_path(path)
        strategies[path.name] = {
            "default_json": f"strategies/{path.name}/default.json",
            "default_json_sha256": sha256_file(path / "default.json"),
            "implementation": implementation.relative_to(root).as_posix(),
            "implementation_sha256": sha256_file(implementation),
        }
    data_files = _tracked_files(root, "data")
    report_files = [path for path in _tracked_files(root, "reports") if path not in RETIRED_FILES]
    contract_hashes = _file_hashes(root, list(CONTRACT_FILES.values()))
    return {
        "schema_version": SCHEMA_VERSION,
        "baseline_commit": baseline_commit,
        **{key: value for key, value in CONTRACT_FILES.items()},
        "contract_sha256": contract_hashes,
        "strategies": strategies,
        "data_files": _file_hashes(root, data_files),
        "report_files": _file_hashes(root, report_files),
    }


def verify_manifest(root: Path, manifest_path: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text())
    problems: list[str] = []
    for section in ("contract_sha256", "data_files", "report_files"):
        for relative, expected in manifest[section].items():
            path = root / relative
            if not path.is_file():
                problems.append(f"missing: {relative}")
            elif sha256_file(path) != expected:
                problems.append(f"changed: {relative}")
    for name, entry in manifest["strategies"].items():
        for key in ("default_json", "implementation"):
            relative = entry[key]
            path = root / relative
            if not path.is_file():
                problems.append(f"missing: {relative}")
            elif sha256_file(path) != entry[f"{key}_sha256"]:
                problems.append(f"changed: {relative}")
        if not name:
            problems.append("strategy name is empty")
    return problems


def write_manifest(root: Path, destination: Path, baseline_commit: str) -> None:
    manifest = build_manifest(root, baseline_commit)
    destination.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    destination = root / "backend/tests/fixtures/v2_baseline_manifest.json"
    write_manifest(root, destination, commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
