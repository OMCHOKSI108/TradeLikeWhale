from dataclasses import replace

import pytest

from backend.core.execution.activation import ActivationGate
from backend.shared.config.settings import Settings


def test_startup_and_restart_are_always_stopped():
    gate = ActivationGate(Settings.from_env({"TRADING_ENABLED": "true"}))
    assert not gate.active
    with pytest.raises(PermissionError):
        gate.require_active()


def test_explicit_paper_activation_and_stop():
    gate = ActivationGate(Settings.from_env({"TRADING_ENABLED": "true"}))
    gate.activate()
    gate.require_active()
    gate.stop()
    assert not gate.active


def test_activation_requires_deployment_permission():
    with pytest.raises(PermissionError):
        ActivationGate(Settings.from_env({})).activate()


def test_live_activation_requires_both_permissions_and_account_match():
    settings = Settings.from_env({"TRADING_MODE": "live", "TRADING_ENABLED": "true"})
    with pytest.raises(PermissionError):
        ActivationGate(settings).activate(account_id="123")
    settings = replace(settings, allow_live_trading=True, mt5_account_id="123")
    gate = ActivationGate(settings)
    with pytest.raises(PermissionError):
        gate.activate(account_id="456")
    assert not gate.active
    gate.activate(account_id="123")
    assert gate.active


def test_failed_reactivation_stops_previously_active_gate():
    settings = Settings.from_env(
        {
            "TRADING_MODE": "live",
            "TRADING_ENABLED": "true",
            "ALLOW_LIVE_TRADING": "true",
            "MT5_ACCOUNT_ID": "123",
        }
    )
    gate = ActivationGate(settings)
    gate.activate(account_id="123")
    with pytest.raises(PermissionError):
        gate.activate(account_id="wrong")
    assert not gate.active


def test_activation_requires_the_selected_broker_toggle():
    settings = Settings.from_env({"TRADING_ENABLED": "true"})
    settings = replace(settings, mt5_trading_enabled=False)

    with pytest.raises(PermissionError, match="MT5 broker is disabled"):
        ActivationGate(settings).activate(broker_name="mt5")


def test_delta_activation_uses_delta_toggle_and_account_identity():
    settings = Settings.from_env({"TRADING_MODE": "live", "TRADING_ENABLED": "true"})
    settings = replace(
        settings,
        trading_provider="delta",
        delta_trading_enabled=True,
        allow_live_trading=True,
        delta_account_id="delta-1",
    )
    gate = ActivationGate(settings)

    gate.activate(account_id="delta-1", broker_name="delta")

    assert gate.active
