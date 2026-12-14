import json
from pathlib import Path

from backend.scripts.baseline_manifest import verify_manifest

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "backend/tests/fixtures/v2_baseline_manifest.json"


def test_v2_baseline_manifest_covers_contracts_and_artifacts():
    manifest = json.loads(MANIFEST.read_text())

    assert manifest["schema_version"] == 1
    assert manifest["baseline_commit"] == "fdf605b"
    assert manifest["api_routes_fixture"] == "backend/tests/fixtures/api_routes.json"
    assert manifest["strategy_hash_fixture"] == "backend/tests/fixtures/strategy_hashes.json"
    assert manifest["strategies"]
    assert manifest["data_files"] == {}
    assert manifest["report_files"] == {}


def test_v2_baseline_manifest_verifies_without_drift():
    assert verify_manifest(ROOT, MANIFEST) == []
