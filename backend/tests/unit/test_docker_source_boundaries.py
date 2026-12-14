"""Docker source copies cover every renovated runtime package."""

from pathlib import Path


def test_backend_and_backtester_are_included_in_backend_image_source():
    dockerfile = Path("infrastructure/docker/backend.Dockerfile").read_text()
    assert "COPY backend backend" in dockerfile
    assert "COPY backtester backtester" in dockerfile


def test_runtime_dependencies_include_yaml_for_registry_specs():
    requirements = Path("infrastructure/requirements/api.txt").read_text()
    assert "PyYAML" in requirements


def test_ci_and_gateway_use_infrastructure_requirements_and_backend_shared():
    workflow = Path(".github/workflows/quality.yml").read_text()
    gateway = Path("infrastructure/docker/gateway.Dockerfile").read_text()

    assert "infrastructure/requirements/dev.txt" in workflow
    assert "requirements-dev.txt" not in workflow
    assert "COPY backend/shared backend/shared" in gateway
    assert "COPY shared shared" not in gateway
