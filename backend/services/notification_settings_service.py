from collections.abc import Callable, Mapping
from typing import Any


class NotificationSettingsService:
    def __init__(
        self,
        *,
        read_state: Callable[[str, dict[str, Any]], Mapping[str, Any]],
        write_state: Callable[[str, dict[str, Any]], None],
        defaults: Mapping[str, Any],
    ) -> None:
        self._read_state = read_state
        self._write_state = write_state
        self._defaults = dict(defaults)

    def get(self, email: str) -> dict[str, Any]:
        return dict(self._read_state(self._key(email), dict(self._defaults)))

    def update(self, email: str, values: Mapping[str, Any]) -> dict[str, Any]:
        current = self.get(email)
        current.update(values)
        if current.get("notification_frequency") not in {"immediate", "hourly", "daily"}:
            current["notification_frequency"] = "immediate"
        self._write_state(self._key(email), current)
        return current

    @staticmethod
    def _key(email: str) -> str:
        return f"notifications:{email}"
