from pathlib import Path


def test_python_shared_services_are_owned_by_backend():
    assert Path("backend/shared/config/settings.py").is_file()
    assert Path("backend/shared/persistence/database.py").is_file()
    assert not Path("shared").exists()
