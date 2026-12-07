from pathlib import Path

import yaml


def test_compose_contains_one_frontend_and_separate_workers():
    document = yaml.safe_load(Path("docker-compose.yml").read_text())
    services = document["services"]
    assert set(services) == {
        "frontend",
        "api",
        "trading-worker",
        "research-worker",
        "postgres",
        "redis",
        "migrate",
        "mt5-terminal",
        "mt5-gateway",
    }
    assert "MT5_PASSWORD" not in services["api"]["environment"]
    assert "MT5_GATEWAY_TOKEN" not in services["research-worker"]["environment"]
    assert "MT5_PASSWORD" not in services["trading-worker"]["environment"]
    assert "MT5_PASSWORD" not in services["research-worker"]["environment"]
    for name, service in services.items():
        environment = service.get("environment", {})
        tunables = {
            "TRADING_MODE",
            "TRADING_ENABLED",
            "ALLOW_LIVE_TRADING",
            "DEFAULT_LOT_SIZE",
            "RISK_PER_TRADE",
            "MAX_POSITIONS",
            "DAILY_LOSS_LIMIT",
            "MAX_DRAWDOWN_PERCENT",
        }
        if name == "mt5-gateway":
            # mt5-gateway reads ALLOW_LIVE_TRADING directly as its own
            # infra-level kill switch (independent of the DB-backed user
            # config), so it is exempt from the rest of this check.
            tunables = tunables - {"ALLOW_LIVE_TRADING"}
        assert not tunables.intersection(environment)
