from fastapi import APIRouter, Depends

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import notification_service

router = APIRouter()


@router.delete("/notifications/{notification_id}")
def delete_single_notification(notification_id: int, email: str = Depends(verify_token)):
    return notification_service.delete([notification_id], email)
