import os

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from backend.services.auth_service import AuthService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
service = AuthService()


def verify_token(request: Request, token: str = Depends(oauth2_scheme)):
    try:
        subject = service.subject(token, request.app.state.jwt_secret)
        if not service.active_subject(subject):
            raise ValueError("Unknown user")
        return subject
    except ValueError:
        raise HTTPException(
            401, "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}
        ) from None


def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    if not service.authenticate(form.username, form.password):
        raise HTTPException(401, "Incorrect username or password")
    token_minutes = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "1440"))
    token = service.issue_token(form.username, request.app.state.jwt_secret, token_minutes)
    return {"access_token": token, "token_type": "bearer"}
