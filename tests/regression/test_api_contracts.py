from pathlib import Path


def test_there_is_one_public_api_and_one_frontend():
    assert Path("apps/api/main.py").is_file()
    assert Path("apps/frontend/package.json").is_file()
    for duplicate in [
        "server",
        "trading_backend",
        "trading_frontend",
        "dashboard.py",
        "backtesting_dashboard",
    ]:
        assert not Path(duplicate).exists(), duplicate
