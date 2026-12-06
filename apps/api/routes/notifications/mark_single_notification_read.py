from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import NotificationIdsRequest
from apps.api.routes.notifications.mark_notifications_read import mark_notifications_read
from shared.persistence.compat import get_db

router = APIRouter()


@router.patch("/notifications/{notification_id}/read")
def mark_single_notification_read(
    notification_id: int, db: Session = Depends(get_db), email: str = Depends(verify_token)
):
    return mark_notifications_read(
        payload=NotificationIdsRequest(notification_ids=[notification_id]), db=db, email=email
    )
