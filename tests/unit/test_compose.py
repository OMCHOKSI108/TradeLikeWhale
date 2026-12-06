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
    }
    assert "MT5_PASSWORD" not in services["api"]["environment"]
    assert "MT5_GATEWAY_TOKEN" not in services["research-worker"]["environment"]
    for service in services.values():
        environment = service.get("environment", {})
        assert not {
            "TRADING_MODE",
            "TRADING_ENABLED",
            "ALLOW_LIVE_TRADING",
            "DEFAULT_LOT_SIZE",
            "RISK_PER_TRADE",
            "MAX_POSITIONS",
            "DAILY_LOSS_LIMIT",
            "MAX_DRAWDOWN_PERCENT",
        }.intersection(environment)
