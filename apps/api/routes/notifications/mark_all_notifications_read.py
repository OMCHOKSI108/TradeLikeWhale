from fastapi import APIRouter, Depends, HTTPException

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import logger, notification_service

router = APIRouter()


@router.patch("/notifications/read-all")
def mark_all_notifications_read(email: str = Depends(verify_token)):
    try:
        return notification_service.mark_all_read(email)
    except Exception as e:
        logger.error(f"Error marking all notifications as read: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}") from e
