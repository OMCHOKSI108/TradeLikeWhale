import getpass
import os

import bcrypt

from backend.shared.persistence.database import SessionLocal, configure
from backend.shared.persistence.models import User


def create_user(email, password):
    if "@" not in email or not 12 <= len(password.encode()) <= 72:
        raise ValueError("Provide an email and a password of 12-72 bytes")
    with SessionLocal.begin() as db:
        user = db.query(User).filter(User.email == email).first()
        if user:
            return False
        db.add(
            User(
                email=email,
                hashed_password=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
                is_active=True,
            )
        )
    return True


def bootstrap_from_env():
    email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if email and password:
        create_user(email, password)


if __name__ == "__main__":
    configure()
    create_user(input("Admin email: "), getpass.getpass("Password (12-72 bytes): "))
