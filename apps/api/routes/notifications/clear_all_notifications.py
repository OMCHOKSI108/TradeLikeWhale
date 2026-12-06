from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.delete("/notifications/clear-all")
def clear_all_notifications(db: Session = Depends(get_db), email: str = Depends(verify_token)):
    try:
        deleted = (
            db.query(Notification)
            .filter(or_(Notification.user_email == email, Notification.user_email.is_(None)))
            .delete(synchronize_session=False)
        )
        db.commit()
        return {"status": "success", "deleted": deleted}
    except Exception as e:
        db.rollback()
        logger.error(f"Error clearing notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error clearing notifications: {e}") from e
