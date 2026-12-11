"""Canonical ownership checks for strategy parameter validation."""


def test_strategy_parameters_are_owned_by_backend_core():
    from backend.core.strategies.parameters import TIMEFRAMES, validate_parameters

    assert TIMEFRAMES["1hr"] == 3600
    assert validate_parameters.__module__ == "backend.core.strategies.parameters"
