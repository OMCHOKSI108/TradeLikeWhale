import json
from pathlib import Path

from jsonschema import validate

from backend.core.strategies.parameters import validate_parameters

ROOT = Path(__file__).resolve().parents[2] / "strategies"


def names():
    return sorted(path.name for path in ROOT.iterdir() if (path / "default.json").is_file())


def load(name):
    if name not in names():
        raise ValueError("Unknown strategy")
    directory = ROOT / name
    document = json.loads((directory / "default.json").read_text())
    validate(document, json.loads((directory / "schema.json").read_text()))
    for config in document["symbols"].values():
        validate_parameters(config.get("hyperparameters", {}))
    return document
