"""Authentication business logic without FastAPI dependency wiring."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt

from shared.persistence.database import SessionLocal
from shared.persistence.models import User


class AuthService:
    def __init__(self, session_factory=SessionLocal) -> None:
        self._session_factory = session_factory

    @staticmethod
    def password_matches(password: str, hashed_password: str) -> bool:
        encoded = password.encode()
        if len(encoded) > 72:
            return False
        try:
            return bcrypt.checkpw(encoded, hashed_password.encode())
        except (ValueError, TypeError):
            return False

    def authenticate(self, username: str, password: str) -> bool:
        with self._session_factory() as db:
            user = db.query(User).filter(User.email == username).first()
            return bool(
                user
                and user.is_active
                and self.password_matches(password, user.hashed_password)
            )

    def active_subject(self, subject: str) -> bool:
        with self._session_factory() as db:
            return bool(
                db.query(User)
                .filter(User.email == subject, User.is_active.is_(True))
                .first()
            )

    @staticmethod
    def issue_token(subject: str, secret: str, minutes: int, *, now: datetime | None = None) -> str:
        issued = (now or datetime.now(UTC)).astimezone(UTC)
        expiry = issued + timedelta(minutes=minutes)
        return jwt.encode(
            {"sub": subject, "exp": expiry}, secret, algorithm="HS256"
        )

    @staticmethod
    def subject(token: str, secret: str) -> str:
        try:
            payload: dict[str, Any] = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
            subject = payload.get("sub")
            if not isinstance(subject, str) or not subject:
                raise ValueError("Invalid token")
            return subject
        except (jwt.PyJWTError, ValueError, TypeError) as error:
            raise ValueError("Invalid token") from error
