import json
from pathlib import Path

from scripts.route_ownership import owner_for_route

ROOT = Path(__file__).resolve().parents[2]


def test_every_legacy_api_route_has_an_explicit_owner():
    routes = json.loads((ROOT / "tests/fixtures/api_routes.json").read_text())

    unresolved = [
        f"{method} {path}"
        for method, path in routes
        if owner_for_route(method, path) is None
    ]

    assert unresolved == []
