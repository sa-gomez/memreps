import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.auth import CurrentUser, Db
from app.models import MemoryItem, User
from app.scheduling import get_scheduler
from app.schemas import ItemCreate, ItemOut, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


def get_owned_item(db: DbSession, user: User, item_id: uuid.UUID) -> MemoryItem:
    """Fetch a non-deleted item belonging to `user`, or 404 (never 403)."""
    item = db.scalar(
        select(MemoryItem).where(
            MemoryItem.id == item_id,
            MemoryItem.user_id == user.id,
            MemoryItem.deleted_at.is_(None),
        )
    )
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return item


@router.get("")
def list_items(user: CurrentUser, db: Db) -> list[ItemOut]:
    items = db.scalars(
        select(MemoryItem)
        .where(MemoryItem.user_id == user.id, MemoryItem.deleted_at.is_(None))
        .order_by(MemoryItem.created_at.desc())
    )
    return [ItemOut.from_item(item) for item in items]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_item(body: ItemCreate, user: CurrentUser, db: Db) -> ItemOut:
    schedule = get_scheduler(user.desired_retention).new_state(datetime.now(UTC))
    item = MemoryItem(
        user_id=user.id,
        original_content_raw=body.content,
        content=body.content.strip(),
        prompt=body.prompt,
        source=body.source,
        notes=body.notes,
        fsrs_state=int(schedule.status),
        fsrs_step=schedule.step,
        stability=schedule.stability,
        difficulty=schedule.difficulty,
        due=schedule.due,
        last_review=schedule.last_review,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return ItemOut.from_item(item)


@router.get("/{item_id}")
def get_item(item_id: uuid.UUID, user: CurrentUser, db: Db) -> ItemOut:
    return ItemOut.from_item(get_owned_item(db, user, item_id))


@router.patch("/{item_id}")
def update_item(item_id: uuid.UUID, body: ItemUpdate, user: CurrentUser, db: Db) -> ItemOut:
    item = get_owned_item(db, user, item_id)
    changes = body.model_dump(exclude_unset=True)
    if "content" in changes and changes["content"] is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "content must not be null")
    for field in ("content", "prompt", "source", "notes"):
        if field in changes:
            setattr(item, field, changes[field])
    db.commit()
    db.refresh(item)
    return ItemOut.from_item(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: uuid.UUID, user: CurrentUser, db: Db) -> Response:
    item = get_owned_item(db, user, item_id)
    item.deleted_at = datetime.now(UTC)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
