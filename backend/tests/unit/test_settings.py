import pytest

from backend.shared.config.settings import Settings


def test_defaults_are_paper_and_stopped():
    settings = Settings.from_env({})
    assert settings.trading_mode == "paper"
    assert not settings.trading_enabled
    assert not settings.allow_live_trading
    assert settings.mt5_trading_enabled
    assert not settings.delta_trading_enabled


@pytest.mark.parametrize("mode", ["PAPER", "invalid", "demo", ""])
def test_unknown_modes_fail_closed(mode):
    with pytest.raises(ValueError):
        Settings.from_env({"TRADING_MODE": mode})


@pytest.mark.parametrize("value", ["perhaps", "2", "", "enabled"])
def test_invalid_booleans_are_rejected(value):
    with pytest.raises(ValueError):
        Settings.from_env({"TRADING_ENABLED": value})


@pytest.mark.parametrize("risk", ["0", "-1", "1.1", "nan", "inf"])
def test_invalid_risk_is_rejected(risk):
    with pytest.raises(ValueError):
        Settings.from_env({"RISK_PER_TRADE": risk})


def test_secrets_do_not_appear_in_settings_repr():
    settings = Settings.from_env({"JWT_SECRET": "private-jwt", "MT5_GATEWAY_TOKEN": "private-mt5"})
    assert "private-jwt" not in repr(settings)
    assert "private-mt5" not in repr(settings)


def test_production_rejects_missing_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings.from_env({"ENVIRONMENT": "production"})


@pytest.mark.parametrize("value", ["nan", "inf", "0", "101", "-1"])
def test_invalid_drawdown_is_rejected(value):
    with pytest.raises(ValueError):
        Settings.from_env({"MAX_DRAWDOWN_PERCENT": value})


@pytest.mark.parametrize("value", ["0", "-1", "101", "1.5"])
def test_invalid_position_limit_is_rejected(value):
    with pytest.raises(ValueError):
        Settings.from_env({"MAX_POSITIONS": value})
