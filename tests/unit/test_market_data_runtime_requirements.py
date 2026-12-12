from pathlib import Path


def test_api_runtime_supports_websocket_upgrade():
    requirements = (Path(__file__).parents[2] / "infrastructure/requirements/api.txt").read_text()

    assert "websockets>=15,<16" in requirements
