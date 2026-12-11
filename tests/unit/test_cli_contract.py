import tomllib
from pathlib import Path


def test_pyproject_exposes_the_documented_tlw_console_command():
    document = tomllib.loads(Path("pyproject.toml").read_text())
    assert document["project"]["scripts"]["tlw"] == "backtester.__main__:main"
