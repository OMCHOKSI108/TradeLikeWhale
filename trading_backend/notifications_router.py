from datetime import datetime
import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import and_, desc, or_
from sqlalchemy.orm import Session

from trading_backend.auth import verify_token
from trading_backend.db_models import Notification, get_db

logger = logging.getLogger(__name__)
router = APIRouter()


# In-memory user settings fallback (lightweight and non-breaking)
_NOTIFICATION_SETTINGS: Dict[str, Dict[str, object]] = {}
_DEFAULT_SETTINGS = {
    "trade_notifications": True,
    "risk_notifications": True,
    "system_notifications": True,
    "email_notifications": False,
    "push_notifications": True,
    "sound_notifications": False,
    "notification_frequency": "immediate",
}


class NotificationCreate(BaseModel):
    type: str
    title: str
    message: str
    level: str = "info"
    trade_ticket: Optional[int] = None
    symbol: Optional[str] = None
    user_email: Optional[str] = None


class NotificationIdsRequest(BaseModel):
    notification_ids: List[int]


class NotificationSettingsUpdate(BaseModel):
    trade_notifications: Optional[bool] = None
    risk_notifications: Optional[bool] = None
    system_notifications: Optional[bool] = None
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    sound_notifications: Optional[bool] = None
    notification_frequency: Optional[str] = None


def _priority_from_level(level: Optional[str]) -> str:
    if not level:
        return "medium"
    m = {
        "info": "low",
        "success": "low",
        "warning": "high",
        "error": "critical",
        "critical": "critical",
        "low": "low",
        "medium": "medium",
        "high": "high",
    }
    return m.get(level.lower(), "medium")


@router.get("/notifications")
async def get_notifications(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    unread_only: bool = Query(False),
    level: Optional[str] = Query(None),
    type_filter: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    # Frontend compatibility params
    type: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    is_read: Optional[bool] = Query(None),
):
    try:
        notif_type = type_filter or type

        query = db.query(Notification).filter(
            or_(Notification.user_email == email, Notification.user_email.is_(None))
        )

        if unread_only:
            query = query.filter(Notification.read.is_(False))

        if is_read is not None:
            query = query.filter(Notification.read.is_(is_read))

        if level:
            query = query.filter(Notification.level == level)

        if notif_type:
            query = query.filter(Notification.type == notif_type)

        notifications = query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()

        items = []
        for n in notifications:
            mapped_priority = _priority_from_level(n.level)
            if priority and mapped_priority != priority:
                continue

            items.append(
                {
                    "id": n.id,
                    "user_id": 0,
                    "type": n.type,
                    "title": n.title,
                    "message": n.message,
                    "priority": mapped_priority,
                    "is_read": bool(n.read),
                    "trade_ticket": n.trade_ticket,
                    "data": {"symbol": n.symbol} if n.symbol else {},
                    "created_at": n.created_at.isoformat() if n.created_at else datetime.utcnow().isoformat(),
                    "read_at": None,
                }
            )

        return {"notifications": items}
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving notifications: {e}")


@router.post("/notifications")
async def create_notification(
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
        raise HTTPException(status_code=500, detail=f"Error creating notification: {e}")


@router.post("/notifications/mark-read")
async def mark_notifications_read(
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
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}")


@router.patch("/notifications/{notification_id}/read")
async def mark_single_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
    return await mark_notifications_read(
        payload=NotificationIdsRequest(notification_ids=[notification_id]),
        db=db,
        email=email,
    )


@router.patch("/notifications/read-all")
async def mark_all_notifications_read(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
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
        raise HTTPException(status_code=500, detail=f"Error updating notifications: {e}")


@router.delete("/notifications")
async def delete_notifications_bulk(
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
        raise HTTPException(status_code=500, detail=f"Error deleting notifications: {e}")


@router.delete("/notifications/{notification_id}")
async def delete_single_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
    return await delete_notifications_bulk(
        payload=NotificationIdsRequest(notification_ids=[notification_id]),
        db=db,
        email=email,
    )


@router.delete("/notifications/clear-all")
async def clear_all_notifications(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
):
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
        raise HTTPException(status_code=500, detail=f"Error clearing notifications: {e}")


@router.get("/notifications/settings")
async def get_notification_settings(email: str = Depends(verify_token)):
    settings = _NOTIFICATION_SETTINGS.get(email, _DEFAULT_SETTINGS.copy())
    return {"settings": settings}


@router.post("/notifications/settings")
async def update_notification_settings(
    payload: NotificationSettingsUpdate,
    email: str = Depends(verify_token),
):
    current = _NOTIFICATION_SETTINGS.get(email, _DEFAULT_SETTINGS.copy())
    for key, value in payload.dict(exclude_none=True).items():
        current[key] = value

    if current.get("notification_frequency") not in {"immediate", "hourly", "daily"}:
        current["notification_frequency"] = "immediate"

    _NOTIFICATION_SETTINGS[email] = current
    return {"status": "success", "settings": current}
