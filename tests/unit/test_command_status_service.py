from types import SimpleNamespace

import pytest

from backend.services.command_status_service import CommandStatusService


def test_command_status_returns_only_a_command_owned_by_the_requesting_user():
    service = CommandStatusService(
        load_command=lambda identifier, email: (
            SimpleNamespace(
                id=identifier,
                status="completed",
                result={"status": "success"},
            )
            if identifier == "command-1" and email == "alice@example.com"
            else None
        )
    )

    assert service.get("command-1", "alice@example.com") == {
        "id": "command-1",
        "status": "completed",
        "result": {"status": "success"},
    }


def test_command_status_rejects_missing_or_foreign_commands():
    service = CommandStatusService(load_command=lambda _identifier, _email: None)

    with pytest.raises(LookupError, match="Command not found"):
        service.get("missing", "alice@example.com")
