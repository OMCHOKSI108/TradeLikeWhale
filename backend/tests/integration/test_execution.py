import pytest

from backend.brokers.paper.broker import PaperBroker
from backend.core.contracts.trading import OrderResult
from backend.core.execution.activation import ActivationGate
from backend.shared.config.settings import Settings
from backend.shared.persistence.migrate import migrate
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.state import read_state
from backend.worker.trading.submit import execute


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'execution.db'}")
    migrate()
    broker = PaperBroker()
    broker.quote("EURUSD", bid=1.1, ask=1.1002)
    gate = ActivationGate(Settings.from_env({"TRADING_ENABLED": "true"}))
    gate.activate()
    return broker, gate, load_config()


def send(setup, side="BUY", stamp=1):
    broker, gate, config = setup
    execute(
        broker,
        gate,
        "EURUSD",
        side,
        stamp,
        {},
        config,
        {"bid": 1.1, "ask": 1.1002},
        0.001,
        {"volume_min": 0.01, "volume_max": 100, "volume_step": 0.01},
    )


def test_duplicate_signal_and_restored_paper_state_do_not_submit_twice(setup):
    send(setup)
    send(setup)
    broker = PaperBroker(state=read_state("paper"))
    assert len(broker.positions()) == 1
    assert len(broker.state["requests"]) == 1
    send((broker, setup[1], setup[2]))
    assert len(broker.state["requests"]) == 1


def test_reversal_closes_previous_position_and_preserves_fixed_lot(setup):
    send(setup)
    send(setup, "SELL", 2)
    assert len(setup[0].history()) == 1
    assert setup[0].positions()[0]["type"] == "SELL"
    assert setup[0].positions()[0]["volume"] == 0.01


def test_invalid_reversal_does_not_close_existing_position(setup):
    send(setup)
    setup[2].lot_size = 0.001
    with pytest.raises(ValueError):
        send(setup, "SELL", 2)
    assert setup[0].positions()[0]["type"] == "BUY"


def test_unknown_submission_stops_execution_and_is_not_retried(setup, monkeypatch):
    calls = []

    def unknown(intent):
        calls.append(intent.request_id)
        return OrderResult(intent.request_id, "unknown")

    monkeypatch.setattr(setup[0], "submit", unknown)
    with pytest.raises(RuntimeError, match="Unknown"):
        send(setup)
    assert not setup[1].active
    setup[1].activate()
    send(setup)
    assert len(calls) == 1
    assert not setup[1].active
