from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import NotificationIdsRequest
from apps.api.routes.notifications.delete_notifications_bulk import delete_notifications_bulk
from shared.persistence.compat import get_db

router = APIRouter()


@router.delete("/notifications/{notification_id}")
def delete_single_notification(
    notification_id: int, db: Session = Depends(get_db), email: str = Depends(verify_token)
):
    return delete_notifications_bulk(
        payload=NotificationIdsRequest(notification_ids=[notification_id]), db=db, email=email
    )
