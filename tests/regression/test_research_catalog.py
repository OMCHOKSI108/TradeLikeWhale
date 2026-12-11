import hashlib
import json
from pathlib import Path

from jsonschema import validate

from backend.core.strategies.registry import names
from research.catalog.source import ResearchSource


def test_research_source_has_a_catalog_owner() -> None:
    assert ResearchSource.__module__ == "research.catalog.source"
    assert not Path("core/strategies/research_source.py").exists()


def test_experiments_have_documented_read_only_bundles():
    assert not Path("strategies/research").exists()
    notebooks = set(Path("research/notebooks/experiments").rglob("*.ipynb"))
    sources = set()
    for directory in Path("research/catalog").iterdir():
        if not directory.is_dir() or not (directory / "default.json").is_file():
            continue
        document = json.loads((directory / "default.json").read_text())
        validate(document, json.loads((directory / "schema.json").read_text()))
        assert document["executable"] is False
        assert directory.name not in names()
        for name in [
            "strategy.md",
            "default.json",
            "schema.json",
            "implementation.py",
            "changelog.md",
        ]:
            assert (directory / name).is_file()
        code = ResearchSource(document["notebook"]).source()
        assert hashlib.sha256(code.encode()).hexdigest() == document["source_sha256"]
        sources.add(Path(document["notebook"]))
    assert sources == notebooks
