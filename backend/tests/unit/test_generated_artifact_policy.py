from pathlib import Path


def test_generated_data_and_reports_are_ignored_for_future_outputs():
    gitignore = Path(".gitignore").read_text().splitlines()

    assert "data/" in gitignore
    assert "reports/" in gitignore
    assert "strategies/*/trades/" in gitignore
