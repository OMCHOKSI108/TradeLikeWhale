from fastapi import APIRouter, Depends

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import notification_service

router = APIRouter()


@router.delete("/notifications/{notification_id}")
def delete_single_notification(notification_id: int, email: str = Depends(verify_token)):
    return notification_service.delete([notification_id], email)
