from fastapi import APIRouter, Depends

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import _DEFAULT_SETTINGS, NotificationSettingsUpdate
from shared.persistence.state import read_state, write_state

router = APIRouter()


@router.post("/notifications/settings")
def update_notification_settings(
    payload: NotificationSettingsUpdate, email: str = Depends(verify_token)
):
    current = read_state("notifications:" + email, _DEFAULT_SETTINGS.copy())
    for key, value in payload.model_dump(exclude_none=True).items():
        current[key] = value
    if current.get("notification_frequency") not in {"immediate", "hourly", "daily"}:
        current["notification_frequency"] = "immediate"
    write_state("notifications:" + email, current)
    return {"status": "success", "settings": current}
