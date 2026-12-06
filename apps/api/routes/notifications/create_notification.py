from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import NotificationCreate, logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.post("/notifications")
def create_notification(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
    try:
        notification = Notification(
            type=notification_data.type,
            title=notification_data.title,
            message=notification_data.message,
            level=notification_data.level,
            trade_ticket=notification_data.trade_ticket,
            symbol=notification_data.symbol,
            user_email=notification_data.user_email or email,
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return {"status": "success", "notification_id": notification.id}
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating notification: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating notification: {e}") from e
