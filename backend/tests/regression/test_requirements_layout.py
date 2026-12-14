from pathlib import Path


def test_requirement_manifests_are_owned_by_infrastructure():
    assert Path("infrastructure/requirements/base.txt").is_file()
    assert Path("infrastructure/requirements/dev.txt").is_file()
    assert not Path("requirements.txt").exists()
    assert not Path("requirements-dev.txt").exists()
