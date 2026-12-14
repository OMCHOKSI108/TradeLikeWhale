import bcrypt
import pytest

from backend.api.main import create_app
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.migrate import migrate
from backend.shared.persistence.models import User
from backend.shared.persistence.models.runtime import Command
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config
from backend.tests.asgi_client import ASGIClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'deployment.db'}"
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
    return client


def authorize_live():
    config = load_config()
    config.trading_mode = "live"
    config.allow_live_trading = True
    save_config(config)


def commands():
    with SessionLocal() as db:
        return [(row.kind, row.status) for row in db.query(Command).all()]


def test_deployment_state_defaults_to_off(client):
    state = client.get("/api/deployment").json()
    assert state["is_running"] is False
    assert state["trading_enabled"] is False


def test_deploy_requires_live_authorization(client):
    response = client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["XAUUSD"]},
    )
    assert response.status_code == 409
    assert commands() == []


def test_deploy_queues_start_for_declared_symbols_only(client):
    authorize_live()
    response = client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["XAUUSD"]},
    )
    assert response.status_code == 202, response.text
    config = load_config()
    assert config.active_strategy_name == "TrendlineBreakTrendVol"
    assert config.symbols_enabled == ["XAUUSD"]
    assert config.trading_enabled is True
    assert commands() == [("start", "pending")]

    rejected = client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["EURUSD"]},
    )
    assert rejected.status_code == 422


def test_running_deployment_cannot_be_silently_replaced(client):
    authorize_live()
    client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["XAUUSD"]},
    )
    config = load_config()
    config.is_running = True
    save_config(config)

    same = client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["XAUUSD"]},
    )
    assert same.status_code == 202
    assert same.json()["status"] == "already-running"

    changed = client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["BTCUSD"]},
    )
    assert changed.status_code == 409


def test_stop_only_stops_entries_and_flatten_is_separate(client):
    authorize_live()
    client.post(
        "/api/deployment/start",
        json={"strategy": "TrendlineBreakTrendVol", "symbols": ["XAUUSD"]},
    )
    stopped = client.post("/api/deployment/stop")
    assert stopped.status_code == 202
    assert load_config().trading_enabled is False
    flattened = client.post("/api/deployment/flatten")
    assert flattened.status_code == 202
    assert [kind for kind, _ in commands()] == ["start", "stop", "emergency-stop"]
