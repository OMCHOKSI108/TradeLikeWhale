import hashlib
import json
from pathlib import Path

from core.strategies.registry import load, names


def test_all_existing_strategy_presets_are_preserved():
    expected = json.loads(Path("tests/fixtures/strategy_hashes.json").read_text())
    assert set(names()) == set(expected)
    for name, signature in expected.items():
        document = load(name)
        assert (
            hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest() == signature
        )
        assert all(
            (Path("strategies") / name / filename).is_file()
            for filename in [
                "strategy.md",
                "default.json",
                "schema.json",
                "python/strategy_v1.py",
                "changelog.md",
            ]
        )
        assert not (Path("strategies") / name / "implementation.py").exists()
