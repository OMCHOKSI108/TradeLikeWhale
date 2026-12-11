from types import SimpleNamespace

import pytest

from backend.services.deployment_service import DeploymentService


def make_service(config, document=None):
    saved = []
    queued = []
    service = DeploymentService(
        load_config=lambda: config,
        save_config=lambda value: saved.append(value),
        read_state=lambda _name, _default: {"running": False, "last_error": None},
        strategy_document=lambda _name: document or {"symbols": ["EURUSD", "GBPUSD"]},
        enqueue_command=lambda kind, payload, email, key: queued.append(
            (kind, payload, email, key)
        )
        or {"id": kind},
    )
    return service, saved, queued


def config(**overrides):
    values = {
        "active_strategy_name": None,
        "symbols_enabled": [],
        "trading_enabled": False,
        "is_running": False,
        "trading_mode": "live",
        "allow_live_trading": True,
        "strategy_params": {"old": 1},
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_start_authorizes_live_execution_and_queues_worker_command():
    service, saved, queued = make_service(config())

    result = service.start("Trendline", ["EURUSD"], "alice@example.com", "key")

    assert result["status"] == "queued"
    assert saved[0].active_strategy_name == "Trendline"
    assert saved[0].symbols_enabled == ["EURUSD"]
    assert saved[0].trading_enabled is True
    assert saved[0].strategy_params == {}
    assert queued == [("start", {}, "alice@example.com", "key")]


def test_start_rejects_unauthorized_live_execution_before_persistence():
    service, saved, queued = make_service(config(allow_live_trading=False))

    with pytest.raises(ValueError, match="not authorized"):
        service.start("Trendline", ["EURUSD"], "alice@example.com", None)

    assert saved == []
    assert queued == []


def test_start_rejects_symbols_not_declared_by_strategy():
    service, saved, queued = make_service(config())

    with pytest.raises(ValueError, match="does not declare USDJPY"):
        service.start("Trendline", ["GBPUSD", "USDJPY"], "alice@example.com", None)

    assert saved == []
    assert queued == []


def test_start_rejects_non_live_yaml_strategy_status():
    service, saved, queued = make_service(
        config(),
        document={
            "symbols": ["EURUSD"],
            "strategy_spec": {"status": "backtesting"},
        },
    )

    with pytest.raises(ValueError, match="status backtesting"):
        service.start("BacktestOnly", ["EURUSD"], "alice@example.com", None)

    assert saved == []
    assert queued == []


def test_start_is_idempotent_for_same_running_deployment():
    service, saved, queued = make_service(
        config(
            active_strategy_name="Trendline",
            symbols_enabled=["EURUSD"],
            is_running=True,
            trading_enabled=True,
        )
    )

    result = service.start("Trendline", ["EURUSD"], "alice@example.com", None)

    assert result["status"] == "already-running"
    assert saved == []
    assert queued == []


def test_stop_disarms_before_queueing_and_flatten_uses_emergency_stop():
    service, saved, queued = make_service(config(trading_enabled=True))

    stopped = service.stop("alice@example.com", "stop-key")
    flattened = service.flatten("alice@example.com", "flatten-key")

    assert stopped["status"] == "queued"
    assert flattened == {"status": "queued", "command": {"id": "emergency-stop"}}
    assert saved[0].trading_enabled is False
    assert saved[1].trading_enabled is False
    assert queued == [
        ("stop", {}, "alice@example.com", "stop-key"),
        ("emergency-stop", {}, "alice@example.com", "flatten-key"),
    ]
