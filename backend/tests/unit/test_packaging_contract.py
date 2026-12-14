import tomllib
from pathlib import Path


def test_wheel_includes_runtime_yaml_metadata():
    document = tomllib.loads(Path("pyproject.toml").read_text())
    package_data = document["tool"]["setuptools"]["package-data"]
    assert "*.yaml" in package_data["backtester"]
    assert "*/strategy.yaml" in package_data["strategies"]
