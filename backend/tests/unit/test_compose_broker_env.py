from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_trading_worker_receives_delta_credentials_from_private_environment():
    compose = (ROOT / "docker-compose.yml").read_text()

    for variable in (
        "DELTA_API_URL",
        "DELTA_API_KEY",
        "DELTA_API_SECRET",
        "DELTA_ACCOUNT_ID",
    ):
        assert f"{variable}: ${{{variable}" in compose
