from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import NotificationIdsRequest, logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.delete("/notifications")
def delete_notifications_bulk(
    payload: NotificationIdsRequest,
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
    try:
        if not payload.notification_ids:
            return {"status": "success", "deleted": 0}
        deleted = (
            db.query(Notification)
            .filter(
                and_(
                    Notification.id.in_(payload.notification_ids),
                    or_(Notification.user_email == email, Notification.user_email.is_(None)),
                )
            )
            .delete(synchronize_session=False)
        )
        db.commit()
        return {"status": "success", "deleted": deleted}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting notifications: {e}") from e
