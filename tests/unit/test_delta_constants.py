from backend.brokers.delta.constants import TIMEFRAMES


def test_delta_timeframes_use_public_resolution_codes() -> None:
    assert TIMEFRAMES["1min"] == "1m"
    assert TIMEFRAMES["1day"] == "1d"
