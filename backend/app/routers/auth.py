from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.auth import Db, create_session, current_session, hash_password, verify_password
from app.models import Session, User
from app.schemas import AuthOut, Credentials, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials, db: Db) -> AuthOut:
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with that email already exists")
    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    token = create_session(db, user)
    db.commit()
    return AuthOut(token=token, user=UserOut.model_validate(user))


@router.post("/login")
def login(body: Credentials, db: Db) -> AuthOut:
    user = db.scalar(select(User).where(User.email == body.email))
    if not verify_password(body.password, user.password_hash if user else None):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    token = create_session(db, user)
    db.commit()
    return AuthOut(token=token, user=UserOut.model_validate(user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(session: Annotated[Session, Depends(current_session)], db: Db) -> Response:
    db.delete(db.merge(session))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
