from pathlib import Path


def test_requirement_manifests_are_owned_by_infrastructure():
    assert Path("infrastructure/requirements/base.txt").is_file()
    assert Path("infrastructure/requirements/dev.txt").is_file()
    assert not Path("requirements.txt").exists()
    assert not Path("requirements-dev.txt").exists()


def test_nested_requirement_includes_are_relative_to_the_manifest_directory():
    assert Path("infrastructure/requirements/base.txt").read_text().strip() == "-r api.txt"
    assert (
        Path("infrastructure/requirements/dev.txt").read_text().splitlines()[0] == "-r worker.txt"
    )
