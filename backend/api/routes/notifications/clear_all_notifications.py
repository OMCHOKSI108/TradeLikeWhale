from fastapi import APIRouter, Depends, HTTPException

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import logger, notification_service

router = APIRouter()


@router.delete("/notifications/clear-all")
def clear_all_notifications(email: str = Depends(verify_token)):
    try:
        return notification_service.clear(email)
    except Exception as e:
        logger.error(f"Error clearing notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error clearing notifications: {e}") from e
