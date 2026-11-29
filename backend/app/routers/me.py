from fastapi import APIRouter

from app.auth import CurrentUser, Db
from app.schemas import UserOut, UserUpdate

router = APIRouter(prefix="/me", tags=["me"])


@router.get("")
def get_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("")
def update_me(body: UserUpdate, user: CurrentUser, db: Db) -> UserOut:
    if body.desired_retention is not None:
        user.desired_retention = body.desired_retention
    db.commit()
    return UserOut.model_validate(user)
