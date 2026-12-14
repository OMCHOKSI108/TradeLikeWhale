from sqlalchemy import text

from backend.shared.persistence.database import SessionLocal


def check_database() -> None:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
