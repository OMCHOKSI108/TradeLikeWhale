import os
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from shared.persistence.database import SessionLocal
from shared.persistence.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def verify_token(request: Request, token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(
            token,
            request.app.state.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        with SessionLocal() as db:
            user = (
                db.query(User)
                .filter(User.email == payload["sub"], User.is_active.is_(True))
                .first()
            )
            if user is None:
                raise ValueError("Unknown user")
        return payload["sub"]
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(
            401, "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}
        ) from None


def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == form.username).first()
        password = form.password.encode()
        if (
            not user
            or not user.is_active
            or len(password) > 72
            or not bcrypt.checkpw(password, user.hashed_password.encode())
        ):
            raise HTTPException(401, "Incorrect username or password")
    token_minutes = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "1440"))
    expiry = datetime.now(UTC) + timedelta(minutes=token_minutes)
    token = jwt.encode(
        {"sub": form.username, "exp": expiry}, request.app.state.jwt_secret, algorithm="HS256"
    )
    return {"access_token": token, "token_type": "bearer"}
