import pytest

from backend.shared.config.settings import Settings
from backend.shared.persistence.commands import enqueue
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.lease import renew_lease
from backend.shared.persistence.migrate import migrate
from backend.shared.persistence.models.runtime import Command
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config
from backend.shared.persistence.state import read_state
from backend.worker.trading.runtime import TradingRuntime


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'worker.db'}")
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    migrate()
    config = load_config()
    config.trading_mode = "paper"
    config.trading_enabled = True
    save_config(config)
    return TradingRuntime(Settings.from_env({"TRADING_ENABLED": "true"}))


def test_worker_stays_stopped_and_only_explicit_command_activates(runtime):
    runtime.tick()
    assert read_state("worker")["running"] is False
    config = load_config()
    config.symbols_enabled = []
    save_config(config)
    enqueue("start", {}, "operator", "start-1")
    runtime.tick()
    assert runtime.gate.active
    with SessionLocal() as db:
        assert db.get(Command, "start-1").status == "completed"
    enqueue("stop", {}, "operator")
    runtime.tick()
    assert not runtime.gate.active


def test_second_worker_cannot_take_account_execution_lease(runtime):
    assert not renew_lease("paper", "another-worker")
    with pytest.raises(RuntimeError, match="lease"):
        TradingRuntime(Settings.from_env({}))


def test_disabled_deployment_rejects_start_without_placing_orders(runtime):
    config = load_config()
    config.trading_enabled = False
    save_config(config)
    enqueue("start", {}, "operator", "rejected-start")
    runtime.tick()
    assert not runtime.gate.active
    assert runtime.broker.positions() == []
    with SessionLocal() as db:
        assert db.get(Command, "rejected-start").status == "failed"


def test_worker_disarms_when_selected_broker_toggle_is_disabled(runtime):
    enqueue("start", {}, "operator", "broker-start")
    runtime.tick()
    assert runtime.gate.active

    config = load_config()
    config.mt5_trading_enabled = False
    save_config(config)
    runtime.tick()

    assert not runtime.gate.active
    assert load_config().is_running is False
    assert read_state("worker")["last_error"] == "MT5 broker disabled"


def test_worker_reads_persisted_provider_selection_before_paper_start(runtime):
    config = load_config()
    config.trading_provider = "delta"
    config.delta_trading_enabled = True
    save_config(config)

    runtime.tick()

    assert runtime.settings.trading_provider == "delta"
    assert runtime.broker.name == "paper"


def test_worker_config_values_include_persisted_provider(runtime):
    config = load_config()

    assert TradingRuntime._config_values(config)["trading_provider"] == config.trading_provider


def test_worker_requires_stop_before_switching_provider(runtime):
    enqueue("start", {}, "operator", "provider-start")
    runtime.tick()
    assert runtime.gate.active

    config = load_config()
    config.trading_provider = "delta"
    config.delta_trading_enabled = True
    save_config(config)
    runtime.tick()

    assert not runtime.gate.active
    assert load_config().is_running is False
    assert "before changing broker provider" in read_state("worker")["last_error"]
