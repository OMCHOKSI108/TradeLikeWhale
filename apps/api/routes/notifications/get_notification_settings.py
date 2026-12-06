from fastapi import APIRouter, Depends

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import _DEFAULT_SETTINGS
from shared.persistence.state import read_state

router = APIRouter()


@router.get("/notifications/settings")
def get_notification_settings(email: str = Depends(verify_token)):
    settings = read_state("notifications:" + email, _DEFAULT_SETTINGS.copy())
    return {"settings": settings}
