import json
import re
import sys
from pathlib import Path

import bcrypt
import pytest

from apps.api.main import create_app
from shared.persistence.database import SessionLocal
from shared.persistence.migrate import migrate
from shared.persistence.models import User
from shared.persistence.models.runtime import Command
from tests.asgi_client import ASGIClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    migrate(url)
    with SessionLocal.begin() as db:
        db.add(
            User(
                email="test@example.local",
                is_active=True,
                hashed_password=bcrypt.hashpw(b"test-password", bcrypt.gensalt(4)).decode(),
            )
        )
    client = ASGIClient(create_app(url))
    token = client.post(
        "/token", data={"username": "test@example.local", "password": "test-password"}
    )
    assert token.status_code == 200, token.text
    client.headers["Authorization"] = f"Bearer {token.json()['access_token']}"
    yield client


def test_api_boots_without_mt5_and_does_not_queue_trades(client):
    assert "MetaTrader5" not in sys.modules
    assert client.get("/health").json()["trading_owner"] == "worker"
    assert client.get("/stats").json()["running"] is False
    with SessionLocal() as db:
        assert db.query(Command).count() == 0


def test_routes_preserve_existing_public_contracts(client):
    def normalize(path):
        return re.sub(r"\{[^}]+\}", "{}", path)

    current = {
        (method.upper(), normalize(path))
        for path, operations in client.app.openapi()["paths"].items()
        for method in operations
    }
    original = json.loads(Path("tests/fixtures/api_routes.json").read_text())
    assert not {(method, normalize(path)) for method, path in original} - current


def test_control_queues_and_deduplicates_without_executing(client):
    for _ in range(2):
        response = client.post(
            "/control", json={"action": "start"}, headers={"Idempotency-Key": "same"}
        )
        assert response.status_code == 202, response.text
    with SessionLocal() as db:
        assert db.query(Command).count() == 1
        assert db.get(Command, "same").status == "pending"
    assert client.get("/stats").json()["running"] is False
    assert (
        client.post(
            "/control", json={"action": "stop"}, headers={"Idempotency-Key": "same"}
        ).status_code
        == 409
    )


def test_strategy_selection_never_starts_worker(client):
    selected = client.post("/api/strategies/EnsembleBestStrategy/activate")
    assert selected.status_code == 200, selected.text
    assert selected.json()["is_running"] is False
    assert client.get("/config").json()["is_running"] is False


def test_config_rejects_invalid_risk_and_does_not_start_trading(client):
    config = client.get("/config").json()
    assert client.post("/config", json={**config, "lot_size": -1}).status_code == 422
    config["is_running"] = True
    assert client.post("/config", json=config).json()["is_running"] is False


def test_authenticated_history_notifications_and_settings(client):
    assert client.get("/api/history/trades").status_code == 200
    assert client.get("/api/history/performance").status_code == 200
    assert client.get("/api/history/export/csv").status_code == 200
    assert client.get("/api/notifications").status_code == 200
    response = client.post("/api/notifications/settings", json={"sound_notifications": True})
    assert response.status_code == 200, response.text
    assert (
        client.get("/api/notifications/settings").json()["settings"]["sound_notifications"] is True
    )
    assert client.delete("/api/notifications/clear-all").status_code == 200


def test_authentication_is_required(client):
    client.headers.pop("Authorization")
    assert client.get("/config").status_code == 401
    assert client.post("/control", json={"action": "start"}).status_code == 401


def test_saving_config_does_not_clear_selected_strategy(client):
    client.post("/api/strategies/EnsembleBestStrategy/activate")
    config = client.get("/config").json()
    config.pop("active_strategy_name")
    result = client.post("/config", json=config)
    assert result.status_code == 200
    assert result.json()["active_strategy_name"] == "EnsembleBestStrategy"
