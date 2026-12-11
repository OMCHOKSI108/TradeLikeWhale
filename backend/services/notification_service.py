from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any


def priority_from_level(level: str | None) -> str:
    if not level:
        return "medium"
    priorities = {
        "info": "low",
        "success": "low",
        "warning": "high",
        "error": "critical",
        "critical": "critical",
        "low": "low",
        "medium": "medium",
        "high": "high",
    }
    return priorities.get(level.lower(), "medium")


class NotificationService:
    def __init__(self, repository: Any) -> None:
        self._repository = repository

    def create(self, payload: dict[str, Any], email: str) -> dict[str, Any]:
        values = dict(payload)
        values["user_email"] = values.get("user_email") or email
        notification = self._repository.create(values)
        return {"status": "success", "notification_id": notification.id}

    def list(self, email: str, **filters: Any) -> dict[str, Sequence[dict[str, Any]]]:
        requested_priority = filters.get("priority")
        notifications = self._repository.list(email, **filters)
        items = []
        for notification in notifications:
            mapped_priority = priority_from_level(notification.level)
            if requested_priority and mapped_priority != requested_priority:
                continue
            items.append(
                {
                    "id": notification.id,
                    "user_id": 0,
                    "type": notification.type,
                    "title": notification.title,
                    "message": notification.message,
                    "priority": mapped_priority,
                    "is_read": bool(notification.read),
                    "trade_ticket": notification.trade_ticket,
                    "data": {"symbol": notification.symbol} if notification.symbol else {},
                    "created_at": notification.created_at.isoformat()
                    if notification.created_at
                    else datetime.now(UTC).isoformat(),
                    "read_at": None,
                }
            )
        return {"notifications": items}

    def mark_read(self, notification_ids: Sequence[int], email: str) -> dict[str, Any]:
        return {
            "status": "success",
            "updated": self._repository.mark_read(notification_ids, email),
        }

    def mark_all_read(self, email: str) -> dict[str, Any]:
        return {"status": "success", "updated": self._repository.mark_all_read(email)}

    def delete(self, notification_ids: Sequence[int], email: str) -> dict[str, Any]:
        return {
            "status": "success",
            "deleted": self._repository.delete(notification_ids, email),
        }

    def clear(self, email: str) -> dict[str, Any]:
        return {"status": "success", "deleted": self._repository.clear(email)}
