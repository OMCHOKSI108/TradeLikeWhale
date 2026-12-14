"""Regenerate preserved research modules from their canonical notebook source."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "research/notebooks/exports.json"


def rendered_exports(root: Path = ROOT) -> dict[str, str]:
    manifest = json.loads((root / "research/notebooks/exports.json").read_text())
    exports = {}
    for destination, source in manifest.items():
        if not destination.startswith(("research/", "backend/brokers/mt5/gateway/diagnostics/")):
            raise ValueError("Only research and terminal diagnostic exports are supported")
        if not source.startswith("research/notebooks/export_sources/"):
            raise ValueError("Canonical export source must be an approved notebook")
        if ".." in Path(source).parts or ".." in Path(destination).parts:
            raise ValueError("Export path escapes repository")
        notebook = json.loads((root / source).read_text())
        code = "\n".join(
            "".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code"
        )
        exports[destination] = (
            f"# Generated from {source}\n# Run: python backend/scripts/export_notebooks.py\n" + code
        )
    return exports


def verify(root: Path = ROOT) -> list[str]:
    return [
        name
        for name, text in rendered_exports(root).items()
        if not (root / name).is_file() or (root / name).read_text() != text
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        problems = verify()
        for name in problems:
            print(f"Stale notebook export: {name}")
        return int(bool(problems))
    for name, text in rendered_exports().items():
        (ROOT / name).write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
