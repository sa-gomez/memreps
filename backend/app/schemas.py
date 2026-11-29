import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.scheduling import ScheduleStatus

DesiredRetention = Field(ge=0.70, le=0.99)


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


# --- Auth / users ---


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=256)

    @field_validator("email")
    @classmethod
    def _lower(cls, value: str) -> str:
        return value.lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    desired_retention: float
    created_at: datetime


class AuthOut(BaseModel):
    token: str
    user: UserOut


class UserUpdate(BaseModel):
    desired_retention: float | None = DesiredRetention


# --- Memory items ---


class ItemCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20_000)
    prompt: str | None = Field(default=None, max_length=5_000)
    source: str | None = Field(default=None, max_length=2_000)
    notes: str | None = Field(default=None, max_length=20_000)

    @field_validator("content")
    @classmethod
    def _content_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must not be blank")
        return value

    @field_validator("prompt", "source", "notes")
    @classmethod
    def _optional(cls, value: str | None) -> str | None:
        return _blank_to_none(value)


class ItemUpdate(BaseModel):
    """Partial update. `original_content_raw` is deliberately not editable."""

    content: str | None = Field(default=None, min_length=1, max_length=20_000)
    prompt: str | None = Field(default=None, max_length=5_000)
    source: str | None = Field(default=None, max_length=2_000)
    notes: str | None = Field(default=None, max_length=20_000)

    @field_validator("content")
    @classmethod
    def _content_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("content must not be blank")
        return value.strip() if value is not None else None

    @field_validator("prompt", "source", "notes")
    @classmethod
    def _optional(cls, value: str | None) -> str | None:
        return _blank_to_none(value)


ScheduleStatusName = Literal["learning", "review", "relearning"]


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    content: str
    original_content_raw: str
    prompt: str | None
    source: str | None
    notes: str | None
    status: ScheduleStatusName
    due: datetime
    last_review: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_item(cls, item) -> "ItemOut":
        return cls.model_validate(
            {
                **{k: getattr(item, k) for k in cls.model_fields if k != "status"},
                "status": ScheduleStatus(item.fsrs_state).name.lower(),
            }
        )


# --- Reviews ---


class IntervalPreview(BaseModel):
    again: datetime
    hard: datetime
    good: datetime
    easy: datetime


class QueueEntry(BaseModel):
    item: ItemOut
    kind: Literal["recall", "reread"]
    front: str
    back: str | None
    previews: IntervalPreview


class QueueOut(BaseModel):
    due_count: int
    entries: list[QueueEntry]
    # When the next item becomes due, if nothing is due now.
    next_due: datetime | None


class ReviewIn(BaseModel):
    rating: Literal[1, 2, 3, 4] = Field(description="1 Again, 2 Hard, 3 Good, 4 Easy")
    duration_ms: int | None = Field(default=None, ge=0, le=86_400_000)


class StatsOut(BaseModel):
    due_now: int
    reviewed_today: int
    total_items: int
