from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.notifications.common import _priority_from_level, logger
from shared.persistence.compat import Notification, get_db

router = APIRouter()


@router.get("/notifications")
def get_notifications(
    db: Session = Depends(get_db),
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
        notifications = (
            query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()
        )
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
                    "created_at": n.created_at.isoformat()
                    if n.created_at
                    else datetime.utcnow().isoformat(),
                    "read_at": None,
                }
            )
        return {"notifications": items}
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving notifications: {e}") from e
