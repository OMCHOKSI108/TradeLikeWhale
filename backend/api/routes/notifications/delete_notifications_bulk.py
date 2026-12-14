from fastapi import APIRouter, Depends, HTTPException

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import (
    NotificationIdsRequest,
    logger,
    notification_service,
)

router = APIRouter()


@router.delete("/notifications")
def delete_notifications_bulk(
    payload: NotificationIdsRequest,
    email: str = Depends(verify_token),
):
    try:
        return notification_service.delete(payload.notification_ids, email)
    except Exception as e:
        logger.error(f"Error deleting notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting notifications: {e}") from e
