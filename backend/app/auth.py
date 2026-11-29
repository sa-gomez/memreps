"""Password hashing and opaque session tokens. See docs/adr/0006."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.config import settings
from app.db import get_db
from app.models import Session, User

_password_hash = PasswordHash.recommended()
# Verified against when the email doesn't exist, so login timing doesn't reveal which emails exist.
_DUMMY_HASH = _password_hash.hash("not-a-real-password")
_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    return (
        _password_hash.verify(password, password_hash or _DUMMY_HASH) and password_hash is not None
    )


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: DbSession, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(
        Session(
            user_id=user.id,
            token_hash=_hash_token(token),
            expires_at=datetime.now(UTC) + timedelta(days=settings.session_days),
        )
    )
    return token


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


def current_session(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Session:
    if credentials is None:
        raise _unauthorized()
    session = db.scalar(
        select(Session).where(Session.token_hash == _hash_token(credentials.credentials))
    )
    if session is None or session.expires_at <= datetime.now(UTC):
        raise _unauthorized()
    return session


def current_user(
    session: Annotated[Session, Depends(current_session)],
    db: Annotated[DbSession, Depends(get_db)],
) -> User:
    user = db.get(User, session.user_id)
    if user is None:
        raise _unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]
Db = Annotated[DbSession, Depends(get_db)]
