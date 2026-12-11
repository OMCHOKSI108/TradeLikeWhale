"""Canonical ownership checks for shared technical indicators."""


def test_indicators_are_owned_by_backend_core():
    from backend.core.indicators import calculate_atr, calculate_rsi

    assert calculate_atr.__module__ == "backend.core.indicators.atr"
    assert calculate_rsi.__module__ == "backend.core.indicators.rsi"
