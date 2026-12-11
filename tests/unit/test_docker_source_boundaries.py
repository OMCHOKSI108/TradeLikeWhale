"""Docker source copies cover every renovated runtime package."""

from pathlib import Path


def test_backend_and_backtester_are_included_in_backend_image_source():
    dockerfile = Path("infrastructure/docker/backend.Dockerfile").read_text()
    assert "COPY backend backend" in dockerfile
    assert "COPY backtester backtester" in dockerfile


def test_runtime_dependencies_include_yaml_for_registry_specs():
    requirements = Path("infrastructure/requirements/api.txt").read_text()
    assert "PyYAML" in requirements
