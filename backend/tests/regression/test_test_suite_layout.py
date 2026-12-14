from pathlib import Path


def test_backend_tests_are_the_canonical_python_test_tree():
    assert Path("backend/tests/unit").is_dir()
    assert Path("backend/tests/integration").is_dir()
    assert not Path("tests").exists()
