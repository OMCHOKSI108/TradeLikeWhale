from fastapi import APIRouter, Depends, HTTPException

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import (
    NotificationIdsRequest,
    logger,
    notification_service,
)

router = APIRouter()


@router.post("/notifications/mark-read")
def mark_notifications_read(
    payload: NotificationIdsRequest,
    email: str = Depends(verify_token),
):
    try:
        return notification_service.mark_read(payload.notification_ids, email)
    except Exception as e:
        logger.error(f"Error marking notifications as read: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}") from e
