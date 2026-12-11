from datetime import UTC, datetime, timedelta

import bcrypt
import pytest

from backend.services.auth_service import AuthService

SECRET = "s" * 32


def test_auth_service_issues_and_validates_required_subject_tokens():
    service = AuthService()
    token = service.issue_token("user@example.local", SECRET, minutes=5, now=datetime.now(UTC))

    assert service.subject(token, SECRET) == "user@example.local"


def test_auth_service_rejects_invalid_or_expired_tokens():
    service = AuthService()
    token = service.issue_token(
        "user@example.local", SECRET, minutes=-1, now=datetime.now(UTC) - timedelta(minutes=2)
    )

    with pytest.raises(ValueError, match="Invalid token"):
        service.subject(token, SECRET)


def test_auth_service_password_check_preserves_72_byte_limit():
    password = b"correct-password"
    hashed = bcrypt.hashpw(password, bcrypt.gensalt(4)).decode()

    assert AuthService.password_matches(password.decode(), hashed)
    assert not AuthService.password_matches("x" * 73, hashed)
