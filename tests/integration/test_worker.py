import pytest

from apps.worker.trading.runtime import TradingRuntime
from shared.config.settings import Settings
from shared.persistence.commands import enqueue
from shared.persistence.database import SessionLocal
from shared.persistence.lease import renew_lease
from shared.persistence.migrate import migrate
from shared.persistence.models.runtime import Command
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import read_state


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
