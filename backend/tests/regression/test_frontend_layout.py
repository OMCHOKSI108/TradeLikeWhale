from pathlib import Path


def test_frontend_is_a_top_level_application():
    assert Path("frontend/package.json").is_file()
    assert Path("frontend/src").is_dir()
    assert not Path("apps/frontend").exists()
