from backend.services.notification_settings_service import NotificationSettingsService

DEFAULTS = {
    "trade_notifications": True,
    "notification_frequency": "immediate",
}


def test_notification_settings_returns_an_independent_default_copy():
    service = NotificationSettingsService(
        read_state=lambda _key, default: default,
        write_state=lambda *_args: None,
        defaults=DEFAULTS,
    )

    settings = service.get("alice@example.com")
    settings["trade_notifications"] = False

    assert service.get("alice@example.com")["trade_notifications"] is True


def test_notification_settings_normalizes_unknown_frequency_before_persisting():
    writes = []
    service = NotificationSettingsService(
        read_state=lambda _key, default: default,
        write_state=lambda key, value: writes.append((key, value)),
        defaults=DEFAULTS,
    )

    result = service.update("alice@example.com", {"notification_frequency": "weekly"})

    assert result["notification_frequency"] == "immediate"
    assert writes == [("notifications:alice@example.com", result)]
