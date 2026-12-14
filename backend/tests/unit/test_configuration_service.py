from types import SimpleNamespace

import pytest

from backend.services.configuration_service import ConfigurationService


def make_service(current=None):
    saved = []
    validated = []
    service = ConfigurationService(
        load_config=lambda: (
            current or SimpleNamespace(active_strategy_name="Trendline", is_running=True)
        ),
        save_config=lambda value: saved.append(value),
        validate_parameters=lambda value: validated.append(value),
    )
    return service, saved, validated


def test_update_validates_parameters_and_preserves_runtime_state():
    service, saved, validated = make_service()
    body = SimpleNamespace(
        trading_mode="live",
        strategy_params={"base": 1, "nested": {"risk_percent": 2}},
        active_strategy_name=None,
        is_running=False,
    )

    result = service.update(body)

    assert result is body
    assert validated == [{"risk_percent": 2}, {"base": 1}]
    assert saved == [body]
    assert body.active_strategy_name == "Trendline"
    assert body.is_running is True


def test_update_allows_paper_execution_without_broker_access():
    service, saved, _ = make_service()
    body = SimpleNamespace(trading_mode="paper", strategy_params={})

    assert service.update(body) is body

    assert saved == [body]


def test_update_rejects_unknown_execution_mode_before_saving():
    service, saved, _ = make_service()
    body = SimpleNamespace(trading_mode="sandbox", strategy_params={})

    with pytest.raises(ValueError, match="Unsupported trading mode"):
        service.update(body)

    assert saved == []


def test_update_propagates_invalid_strategy_parameters():
    def reject(_value):
        raise ValueError("invalid parameter")

    service = ConfigurationService(
        load_config=lambda: SimpleNamespace(active_strategy_name="Trendline", is_running=False),
        save_config=lambda _value: pytest.fail("must not save invalid config"),
        validate_parameters=reject,
    )

    with pytest.raises(ValueError, match="invalid parameter"):
        service.update(SimpleNamespace(trading_mode="live", strategy_params={"x": 1}))
