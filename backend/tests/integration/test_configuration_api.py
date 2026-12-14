from backend.shared.persistence.commands import enqueue


def test_config_exposes_and_persists_independent_broker_toggles(client):
    config = client.get("/api/config").json()
    assert config["trading_provider"] == "mt5"
    assert config["mt5_trading_enabled"] is True
    assert config["delta_trading_enabled"] is False

    result = client.post(
        "/api/config",
        json={
            **config,
            "trading_provider": "delta",
            "mt5_trading_enabled": False,
            "delta_trading_enabled": True,
        },
    )

    assert result.status_code == 200
    persisted = client.get("/api/config").json()
    assert persisted["trading_provider"] == "delta"
    assert persisted["mt5_trading_enabled"] is False
    assert persisted["delta_trading_enabled"] is True


def test_config_can_select_paper_mode_without_authorizing_live_trading(client):
    config = client.get("/api/config").json()

    result = client.post("/api/config", json={**config, "trading_mode": "paper"})

    assert result.status_code == 200
    assert result.json()["trading_mode"] == "paper"
    assert result.json()["allow_live_trading"] is False


def test_command_status_returns_only_the_authenticated_users_command(client):
    queued = enqueue("stop", {}, "test@example.local", "status-command")

    result = client.get("/api/commands/status-command")

    assert result.status_code == 200
    assert result.json() == {
        "id": "status-command",
        "status": "pending",
        "result": {},
    }
    assert queued["command_id"] == "status-command"


def test_command_status_hides_commands_owned_by_another_user(client):
    enqueue("stop", {}, "other@example.local", "foreign-command")

    result = client.get("/api/commands/foreign-command")

    assert result.status_code == 404
