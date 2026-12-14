from fastapi import APIRouter, Depends

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import _DEFAULT_SETTINGS, NotificationSettingsUpdate
from backend.services.notification_settings_service import NotificationSettingsService
from backend.shared.persistence.state import read_state, write_state

router = APIRouter()
service = NotificationSettingsService(
    read_state=read_state,
    write_state=write_state,
    defaults=_DEFAULT_SETTINGS,
)


@router.post("/notifications/settings")
def update_notification_settings(
    payload: NotificationSettingsUpdate, email: str = Depends(verify_token)
):
    current = service.update(email, payload.model_dump(exclude_none=True))
    return {"status": "success", "settings": current}
