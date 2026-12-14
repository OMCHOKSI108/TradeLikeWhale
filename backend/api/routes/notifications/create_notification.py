from fastapi import APIRouter, Depends, HTTPException

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import NotificationCreate, logger, notification_service

router = APIRouter()


@router.post("/notifications")
def create_notification(
    notification_data: NotificationCreate,
    email: str = Depends(verify_token),
):
    try:
        return notification_service.create(notification_data.model_dump(), email)
    except Exception as e:
        logger.error(f"Error creating notification: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating notification: {e}") from e
