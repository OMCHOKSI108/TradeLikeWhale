from backtester.artifacts import bucket, safe_run_id
from research.backtesting.artefacts import bucket as legacy_bucket


def test_stored_run_value_helpers_have_a_canonical_boundary() -> None:
    assert safe_run_id("run/one") == "run_one"
    assert bucket is legacy_bucket
    assert bucket([] , lambda _: "empty") == []
