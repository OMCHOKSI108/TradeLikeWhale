"""Target strategy-registry boundary during the bundle migration."""

import importlib

import yaml

from backend.core.strategies.parameters import validate_parameters
from backend.core.strategies.registry import ROOT, load

STRATEGY_STATUSES = {"draft", "backtesting", "paper", "live", "retired"}


def names() -> list[str]:
    """Discover executable target bundles from YAML, excluding the template."""
    return sorted(
        path.name
        for path in ROOT.iterdir()
        if path.is_dir() and path.name != "_template" and (path / "strategy.yaml").is_file()
    )


def spec(name: str) -> dict:
    """Load additive YAML metadata without changing the legacy JSON contract."""
    if name not in names():
        raise ValueError("Unknown strategy")
    path = ROOT / name / "strategy.yaml"
    if not path.is_file():
        raise ValueError(f"Strategy {name} has no strategy.yaml")
    document = yaml.safe_load(path.read_text())
    if not isinstance(document, dict) or document.get("id") != name:
        raise ValueError(f"Invalid strategy spec for {name}")
    version = document.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError(f"Strategy {name} has an invalid version")
    status = document.get("status")
    if status not in STRATEGY_STATUSES:
        raise ValueError(f"Strategy {name} has an invalid status")
    runtime = document.get("runtime")
    if not isinstance(runtime, str) or ":" not in runtime:
        raise ValueError(f"Strategy {name} has an invalid runtime")
    implementation = document.get("implementation")
    if not isinstance(implementation, str) or not (path.parent / implementation).is_file():
        raise ValueError(f"Strategy {name} has an invalid implementation reference")
    artifacts = document.get("artifacts")
    if not isinstance(artifacts, dict) or set(artifacts) != {"pinescript", "mql5"}:
        raise ValueError(f"Strategy {name} has invalid compatibility artifacts")
    for kind, reference in artifacts.items():
        if reference is not None and (
            not isinstance(reference, str) or not (path.parent / reference).resolve().is_file()
        ):
            raise ValueError(f"Strategy {name} has an invalid {kind} artifact reference")
    overrides = document.get("overrides", {})
    if not isinstance(overrides, dict):
        raise ValueError(f"Strategy {name} has invalid overrides")
    for symbol, entry in overrides.items():
        if not isinstance(symbol, str) or not isinstance(entry, dict):
            raise ValueError(f"Strategy {name} has invalid override for {symbol}")
        parameters = entry.get(
            "params", {key: value for key, value in entry.items() if key != "timeframe"}
        )
        timeframe = entry.get("timeframe")
        if timeframe is not None and not isinstance(timeframe, str):
            raise ValueError(f"Strategy {name} has invalid override for {symbol}")
        if not isinstance(parameters, dict):
            raise ValueError(f"Strategy {name} has invalid override for {symbol}")
        if timeframe is not None:
            parameters = {**parameters, "timeframe": timeframe}
        try:
            validate_parameters(parameters)
        except ValueError as exc:
            raise ValueError(f"Strategy {name} has invalid override for {symbol}: {exc}") from exc
    if not (path.parent / "CHANGELOG.md").is_file():
        raise ValueError(f"Strategy {name} is missing CHANGELOG.md")
    if not (path.parent / "backtests/README.md").is_file():
        raise ValueError(f"Strategy {name} is missing backtests/README.md")
    return document


def build_runtime(name: str, parameters: dict):
    """Instantiate the runtime factory declared by a strategy YAML spec."""
    document = spec(name)
    implementation = document["implementation"]
    module_name = f"strategies.{name}.{implementation.removesuffix('.py').replace('/', '.')}"
    module = importlib.import_module(module_name)
    factory = getattr(module, "Strategy", None)
    if not callable(factory):
        raise ValueError(f"Strategy {name} implementation has no Strategy factory")
    runtime = factory(parameters)
    if not callable(getattr(runtime, "decide", None)):
        raise ValueError(f"Strategy {name} runtime has no decide protocol")
    return runtime


__all__ = ["ROOT", "build_runtime", "load", "names", "spec"]
