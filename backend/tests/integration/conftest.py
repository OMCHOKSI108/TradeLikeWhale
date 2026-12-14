import bcrypt
import pytest

from backend.api.main import create_app
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.migrate import migrate
from backend.shared.persistence.models import User
from backend.tests.asgi_client import ASGIClient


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
