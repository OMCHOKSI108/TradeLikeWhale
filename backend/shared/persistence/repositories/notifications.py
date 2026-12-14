from collections.abc import Sequence
from typing import Any

from sqlalchemy import and_, desc, or_

from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models.notifications import Notification


class NotificationRepository:
    def __init__(self, session_factory: Any = SessionLocal) -> None:
        self._session_factory = session_factory

    def create(self, values: dict[str, Any]) -> Notification:
        with self._session_factory.begin() as db:
            notification = Notification(**values)
            db.add(notification)
            db.flush()
            return notification

    def list(
        self,
        email: str,
        *,
        unread_only: bool = False,
        is_read: bool | None = None,
        level: str | None = None,
        notif_type: str | None = None,
        limit: int = 200,
        offset: int = 0,
        priority: str | None = None,
    ) -> Sequence[Notification]:
        del priority
        with self._session_factory() as db:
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
            return query.order_by(desc(Notification.created_at)).offset(offset).limit(limit).all()

    def mark_read(self, notification_ids: Sequence[int], email: str) -> int:
        if not notification_ids:
            return 0
        with self._session_factory.begin() as db:
            return (
                db.query(Notification)
                .filter(
                    and_(
                        Notification.id.in_(notification_ids),
                        or_(Notification.user_email == email, Notification.user_email.is_(None)),
                    )
                )
                .update({"read": True}, synchronize_session=False)
            )

    def mark_all_read(self, email: str) -> int:
        with self._session_factory.begin() as db:
            return (
                db.query(Notification)
                .filter(
                    and_(
                        or_(Notification.user_email == email, Notification.user_email.is_(None)),
                        Notification.read.is_(False),
                    )
                )
                .update({"read": True}, synchronize_session=False)
            )

    def delete(self, notification_ids: Sequence[int], email: str) -> int:
        if not notification_ids:
            return 0
        with self._session_factory.begin() as db:
            return (
                db.query(Notification)
                .filter(
                    and_(
                        Notification.id.in_(notification_ids),
                        or_(Notification.user_email == email, Notification.user_email.is_(None)),
                    )
                )
                .delete(synchronize_session=False)
            )

    def clear(self, email: str) -> int:
        with self._session_factory.begin() as db:
            return (
                db.query(Notification)
                .filter(or_(Notification.user_email == email, Notification.user_email.is_(None)))
                .delete(synchronize_session=False)
            )
