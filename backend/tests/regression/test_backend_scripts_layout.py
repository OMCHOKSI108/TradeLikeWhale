from pathlib import Path


def test_quality_scripts_are_backend_owned():
    assert Path("backend/scripts/check_architecture.py").is_file()
    assert Path("backend/scripts/route_ownership.py").is_file()
    assert not Path("scripts").exists()
