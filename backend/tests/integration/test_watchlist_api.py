import asyncio
from datetime import UTC, datetime, timedelta

import bcrypt
import httpx
import pytest

from backend.api.main import create_app
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.migrate import migrate
from backend.shared.persistence.models import User
from backend.shared.persistence.state import write_state


class _Client:
    def __init__(self, app):
        self.app = app
        self.headers = {}

    def request(self, method, path, **kwargs):
        headers = {**self.headers, **kwargs.pop("headers", {})}

        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(self.app), base_url="http://test"
            ) as client:
                return await client.request(method, path, headers=headers, **kwargs)

        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(send())
        finally:
            loop.close()


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'watchlist_api.db'}"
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
    api = _Client(create_app(url))
    token = api.request(
        "POST", "/token", data={"username": "test@example.local", "password": "test-password"}
    )
    assert token.status_code == 200
    api.headers["Authorization"] = f"Bearer {token.json()['access_token']}"
    return api


def test_watchlist_crud_and_live_snapshot_merge(client):
    resp = client.request("GET", "/api/watchlist")
    assert resp.status_code == 200
    assert "no-store" in resp.headers.get("cache-control", "")
    body = resp.json()
    assert body["stale"] is True
    assert "GOLD.i#" in body["symbols"]

    write_state(
        "watchlist_quotes",
        {
            "items": [
                {
                    "symbol": "GOLD.i#",
                    "broker_symbol": "GOLD.i#",
                    "available": True,
                    "bid": 2655.4,
                    "ask": 2655.9,
                    "price": 2655.4,
                    "change": 15.4,
                    "change_percent": 0.58,
                }
            ],
            "updated_at": datetime.now(UTC).isoformat(),
            "mode": "live",
            "error": None,
        },
    )
    fresh = client.request("GET", "/api/watchlist").json()
    assert fresh["stale"] is False
    gold_item = next(item for item in fresh["items"] if item["symbol"] == "GOLD.i#")
    assert gold_item["price"] == 2655.4
    assert gold_item["change"] == 15.4

    added = client.request("POST", "/api/watchlist/symbols", json={"symbol": "XAUUSD#"})
    assert added.status_code == 200
    assert "XAUUSD#" in added.json()["symbols"]

    removed = client.request("DELETE", "/api/watchlist/symbols", params={"symbol": "GOLD.i#"})
    assert removed.status_code == 200
    assert "GOLD.i#" not in removed.json()["symbols"]


def test_connection_endpoint_uses_worker_snapshot_and_selected_provider(client):
    write_state(
        "worker",
        {
            "provider": "mt5",
            "broker_connected": True,
            "updated_at": datetime.now(UTC).isoformat(),
        },
    )

    connected = client.request("GET", "/api/connection", params={"source": "mt5"})
    assert connected.status_code == 200
    assert connected.json()["status"] == "connected"

    wrong_provider = client.request("GET", "/api/connection", params={"source": "delta"})
    assert wrong_provider.status_code == 200
    assert wrong_provider.json()["status"] == "disconnected"

    replaced = client.request(
        "PUT", "/api/watchlist", json={"symbols": ["EURUSD", "EURUSD", "BTCUSD#"]}
    )
    assert replaced.status_code == 200
    assert replaced.json()["symbols"] == ["EURUSD", "BTCUSD#"]


def test_watchlist_validation_and_staleness(client):
    bad = client.request("POST", "/api/watchlist/symbols", json={"symbol": "../bad"})
    assert bad.status_code == 422

    too_many = client.request(
        "PUT", "/api/watchlist", json={"symbols": [f"SYM{i}" for i in range(31)]}
    )
    assert too_many.status_code == 422

    write_state(
        "watchlist_quotes",
        {
            "items": [],
            "updated_at": (datetime.now(UTC) - timedelta(seconds=30)).isoformat(),
            "mode": "live",
            "error": None,
        },
    )
    assert client.request("GET", "/api/watchlist").json()["stale"] is True


def test_symbols_search_prioritizes_prefix_and_respects_limit(client):
    write_state("symbols", ["XAUUSD#", "GOLD.i#", "EURGOLD", "GOLD_MINI", "EURUSD"])
    resp = client.request("GET", "/api/symbols/search", params={"q": "GOLD", "limit": 2})
    assert resp.status_code == 200
    data = resp.json()
    assert data["symbols"] == ["GOLD.i#", "GOLD_MINI"]
    assert data["total_available"] == 3


def test_source_switch_keeps_watchlists_and_symbol_search_scoped(client):
    write_state("symbols:delta", ["BTCUSD", "ETHUSD"])
    write_state("symbols:mt5", ["EURUSD"])
    write_state("watchlist:delta", {"symbols": []})

    delta = client.request("GET", "/api/watchlist", params={"source": "delta"})
    assert delta.status_code == 200
    assert delta.json()["source"] == "delta"

    added = client.request(
        "POST", "/api/watchlist/symbols", params={"source": "delta"}, json={"symbol": "BTCUSD"}
    )
    assert added.status_code == 200
    assert added.json()["symbols"] == ["BTCUSD"]

    rejected = client.request(
        "POST", "/api/watchlist/symbols", params={"source": "delta"}, json={"symbol": "EURUSD"}
    )
    assert rejected.status_code == 422

    mt5 = client.request("GET", "/api/watchlist", params={"source": "mt5"})
    assert mt5.status_code == 200
    assert mt5.json()["symbols"] != ["BTCUSD"]

    search = client.request("GET", "/api/symbols/search", params={"source": "delta", "q": "BTC"})
    assert search.json()["symbols"] == ["BTCUSD"]
