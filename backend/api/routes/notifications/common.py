import logging

from fastapi import APIRouter
from pydantic import BaseModel

from backend.services.notification_service import NotificationService, priority_from_level
from backend.shared.persistence.repositories.notifications import NotificationRepository

router = APIRouter()


class NotificationCreate(BaseModel):
    type: str
    title: str
    message: str
    level: str = "info"
    trade_ticket: int | None = None
    symbol: str | None = None
    user_email: str | None = None


class NotificationIdsRequest(BaseModel):
    notification_ids: list[int]


class NotificationSettingsUpdate(BaseModel):
    trade_notifications: bool | None = None
    risk_notifications: bool | None = None
    system_notifications: bool | None = None
    email_notifications: bool | None = None
    push_notifications: bool | None = None
    sound_notifications: bool | None = None
    notification_frequency: str | None = None


def _priority_from_level(level: str | None) -> str:
    if not level:
        return "medium"
    m = {
        "info": "low",
        "success": "low",
        "warning": "high",
        "error": "critical",
        "critical": "critical",
        "low": "low",
        "medium": "medium",
        "high": "high",
    }
    return m.get(level.lower(), "medium")


_DEFAULT_SETTINGS = {
    "trade_notifications": True,
    "risk_notifications": True,
    "system_notifications": True,
    "email_notifications": False,
    "push_notifications": True,
    "sound_notifications": False,
    "notification_frequency": "immediate",
}
logger = logging.getLogger(__name__)
_priority_from_level = priority_from_level
notification_service = NotificationService(NotificationRepository())
