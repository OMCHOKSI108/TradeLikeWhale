"""Broker-specific backtest cost profile contracts."""

import pytest

from backtester.config import config_from_mapping
from backtester.costs import load_cost_profile


def test_cost_profiles_are_available_for_each_supported_broker():
    assert load_cost_profile("paper")["commission_per_lot"] == 0.0
    assert load_cost_profile("mt5")["slippage_bps"] >= 0
    assert load_cost_profile("delta")["spread_bps"] >= 0


def test_unknown_cost_profile_is_rejected():
    with pytest.raises(ValueError, match="Unknown cost profile"):
        load_cost_profile("live-secret-broker")


def test_cost_profile_is_recorded_in_validated_backtest_config():
    config = config_from_mapping({"symbol": "BTCUSD", "timeframe": "1hr", "cost_profile": "delta"})
    assert config.cost_profile == "delta"


def test_funding_cost_is_validated_and_defaults_to_zero():
    config = config_from_mapping({"symbol": "BTCUSD", "timeframe": "1hr"})
    assert config.costs.funding_per_lot_per_day == 0.0
    configured = config_from_mapping(
        {
            "symbol": "BTCUSD",
            "timeframe": "1hr",
            "costs": {"funding_per_lot_per_day": 3.5},
        }
    )
    assert configured.costs.funding_per_lot_per_day == 3.5


def test_negative_funding_is_allowed_as_a_credit():
    config = config_from_mapping(
        {
            "symbol": "BTCUSD",
            "timeframe": "1hr",
            "costs": {"funding_per_lot_per_day": -2.0},
        }
    )
    assert config.costs.funding_per_lot_per_day == -2.0


def test_leverage_override_changes_required_margin_rate_without_changing_balance():
    config = config_from_mapping(
        {
            "symbol": "BTCUSD",
            "timeframe": "1hr",
            "initial_balance": 100.0,
            "leverage": 100.0,
        }
    )

    assert config.initial_balance == 100.0
    assert config.leverage == 100.0
    assert config.spec().margin_rate == pytest.approx(0.01)
