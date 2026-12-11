from collections.abc import Callable
from typing import Any


class CommandStatusService:
    """Read command state without exposing persistence details to a router."""

    def __init__(self, *, load_command: Callable[[str, str], Any | None]) -> None:
        self._load_command = load_command

    def get(self, identifier: str, email: str) -> dict[str, Any]:
        command = self._load_command(identifier, email)
        if command is None:
            raise LookupError("Command not found")
        return {
            "id": command.id,
            "status": command.status,
            "result": command.result,
        }
