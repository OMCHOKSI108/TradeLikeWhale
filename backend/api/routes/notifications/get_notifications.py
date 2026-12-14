from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.auth import verify_token
from backend.api.routes.notifications.common import logger, notification_service

router = APIRouter()


@router.get("/notifications")
def get_notifications(
    email: str = Depends(verify_token),
    unread_only: bool = Query(False),
    level: str | None = Query(None),
    type_filter: str | None = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    type: str | None = Query(None),
    priority: str | None = Query(None),
    is_read: bool | None = Query(None),
):
    try:
        return notification_service.list(
            email,
            unread_only=unread_only,
            level=level,
            notif_type=type_filter or type,
            limit=limit,
            offset=offset,
            priority=priority,
            is_read=is_read,
        )
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving notifications: {e}") from e
