from types import SimpleNamespace

from backend.services.notification_service import NotificationService


class Repository:
    def __init__(self):
        self.created = []
        self.operations = []

    def create(self, values):
        self.created.append(values)
        return SimpleNamespace(id=7)

    def list(self, email, **filters):
        self.operations.append(("list", email, filters))
        return [
            SimpleNamespace(
                id=3,
                type="risk",
                title="Margin warning",
                message="Low margin",
                level="warning",
                trade_ticket=None,
                symbol="EURUSD",
                read=False,
                created_at=None,
            )
        ]


def test_notification_service_uses_authenticated_email_when_create_payload_omits_owner():
    repository = Repository()
    service = NotificationService(repository)

    result = service.create(
        {
            "type": "trade",
            "title": "Opened",
            "message": "Position opened",
            "level": "info",
            "user_email": None,
        },
        "alice@example.com",
    )

    assert result == {"status": "success", "notification_id": 7}
    assert repository.created[0]["user_email"] == "alice@example.com"


def test_notification_service_maps_notifications_and_forwards_filters():
    repository = Repository()
    service = NotificationService(repository)

    result = service.list("alice@example.com", unread_only=True, priority="high")

    assert result["notifications"][0]["priority"] == "high"
    assert result["notifications"][0]["data"] == {"symbol": "EURUSD"}
    assert repository.operations == [
        (
            "list",
            "alice@example.com",
            {"unread_only": True, "priority": "high"},
        )
    ]
