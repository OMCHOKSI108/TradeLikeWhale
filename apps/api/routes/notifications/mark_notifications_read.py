from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import NotificationIdsRequest, logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.post("/notifications/mark-read")
def mark_notifications_read(
    payload: NotificationIdsRequest,
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
    try:
        if not payload.notification_ids:
            return {"status": "success", "updated": 0}
        updated = (
            db.query(Notification)
            .filter(
                and_(
                    Notification.id.in_(payload.notification_ids),
                    or_(Notification.user_email == email, Notification.user_email.is_(None)),
                )
            )
            .update({"read": True}, synchronize_session=False)
        )
        db.commit()
        return {"status": "success", "updated": updated}
    except Exception as e:
        db.rollback()
        logger.error(f"Error marking notifications as read: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}") from e
