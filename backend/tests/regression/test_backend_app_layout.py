from pathlib import Path


def test_api_and_workers_are_owned_by_backend_package():
    assert Path("backend/api/main.py").is_file()
    assert Path("backend/worker/main.py").is_file()
    assert Path("backend/worker/trading/runtime.py").is_file()
    assert Path("backend/worker/research/jobs.py").is_file()
    assert not Path("apps/api").exists()
    assert not Path("apps/worker").exists()
