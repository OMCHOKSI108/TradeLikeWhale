from datetime import timedelta

from sqlalchemy import or_, update
from sqlalchemy.exc import IntegrityError

from backend.shared.clock import utcnow
from backend.shared.persistence.database import SessionLocal
from backend.shared.persistence.models.runtime import AccountLease


def renew_lease(account_id, owner, seconds=30):
    now = utcnow()
    with SessionLocal.begin() as db:
        updated = db.execute(
            update(AccountLease)
            .where(
                AccountLease.id == account_id,
                or_(AccountLease.owner == owner, AccountLease.expires_at < now),
            )
            .values(owner=owner, expires_at=now + timedelta(seconds=seconds))
        )
        if getattr(updated, "rowcount", 0):
            return True
        try:
            with db.begin_nested():
                db.add(
                    AccountLease(
                        id=account_id, owner=owner, expires_at=now + timedelta(seconds=seconds)
                    )
                )
                db.flush()
            return True
        except IntegrityError:
            return False
