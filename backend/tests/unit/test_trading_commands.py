from types import SimpleNamespace

import backend.worker.trading.commands as commands
from backend.core.contracts.trading import OrderResult


class RecordingBroker:
    def __init__(self):
        self.submits = 0

    def submit(self, _intent):
        self.submits += 1
        return OrderResult("manual-1", "accepted", "ticket-1")

    def account_id(self):
        return "paper"

    def positions(self):
        return []


class DisarmedGate:
    active = False

    def require_active(self):
        raise PermissionError("Explicit worker activation is required")

    def stop(self):
        return None


class ArmedGate:
    active = True

    def __init__(self):
        self.required = False

    def require_active(self):
        self.required = True

    def stop(self):
        return None


def test_manual_submit_is_blocked_before_broker_mutation_when_disarmed(monkeypatch):
    broker = RecordingBroker()
    finished = []
    monkeypatch.setattr(commands, "finish", lambda *args: finished.append(args))
    monkeypatch.setattr(commands, "load_config", lambda: SimpleNamespace(is_running=False))
    monkeypatch.setattr(commands, "save_config", lambda _config: None)

    commands.dispatch(
        {
            "id": "command-1",
            "kind": "manual-submit",
            "payload": {
                "request_id": "manual-1",
                "symbol": "EURUSD",
                "action": "BUY",
                "volume": "0.01",
                "stop_loss": "1.09",
                "take_profit": "1.11",
            },
        },
        broker,
        DisarmedGate(),
    )

    assert broker.submits == 0
    assert finished and finished[0][1]["error"] == "Explicit worker activation is required"


def test_manual_submit_requires_and_uses_an_active_gate(monkeypatch):
    broker = RecordingBroker()
    gate = ArmedGate()
    finished = []
    monkeypatch.setattr(commands, "finish", lambda *args: finished.append(args))
    monkeypatch.setattr(commands, "load_config", lambda: SimpleNamespace(is_running=False))
    monkeypatch.setattr(commands, "save_config", lambda _config: None)

    commands.dispatch(
        {
            "id": "command-2",
            "kind": "manual-submit",
            "payload": {
                "request_id": "manual-1",
                "symbol": "EURUSD",
                "action": "BUY",
                "volume": "0.01",
                "stop_loss": "1.09",
                "take_profit": "1.11",
            },
        },
        broker,
        gate,
    )

    assert gate.required is True
    assert broker.submits == 1
    assert finished[0][1] == {"status": "success", "running": True}
