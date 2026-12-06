from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.patch("/notifications/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db), email: str = Depends(verify_token)):
    try:
        updated = (
            db.query(Notification)
            .filter(
                and_(
                    or_(Notification.user_email == email, Notification.user_email.is_(None)),
                    Notification.read.is_(False),
                )
            )
            .update({"read": True}, synchronize_session=False)
        )
        db.commit()
        return {"status": "success", "updated": updated}
    except Exception as e:
        db.rollback()
        logger.error(f"Error marking all notifications as read: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}") from e
