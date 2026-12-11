from pathlib import Path

from backtester.artifacts import bucket, safe_run_id
from backtester.run_artifacts import store_run


def test_stored_run_value_helpers_have_a_canonical_boundary() -> None:
    assert safe_run_id("run/one") == "run_one"
    assert bucket([], lambda _: "empty") == []


def test_stored_run_writer_has_a_canonical_boundary() -> None:
    assert store_run.__module__ == "backtester.run_artifacts"
    assert not Path("research/backtesting/artefacts.py").exists()
