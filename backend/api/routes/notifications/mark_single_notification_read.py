from fastapi import APIRouter, Depends

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import notification_service

router = APIRouter()


@router.patch("/notifications/{notification_id}/read")
def mark_single_notification_read(notification_id: int, email: str = Depends(verify_token)):
    return notification_service.mark_read([notification_id], email)
