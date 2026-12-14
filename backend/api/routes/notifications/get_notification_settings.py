from fastapi import APIRouter, Depends

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import _DEFAULT_SETTINGS
from backend.services.notification_settings_service import NotificationSettingsService
from backend.shared.persistence.state import read_state, write_state

router = APIRouter()
service = NotificationSettingsService(
    read_state=read_state,
    write_state=write_state,
    defaults=_DEFAULT_SETTINGS,
)


@router.get("/notifications/settings")
def get_notification_settings(email: str = Depends(verify_token)):
    return {"settings": service.get(email)}
