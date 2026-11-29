import uuid
from datetime import UTC, datetime, time

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.auth import CurrentUser, Db
from app.models import MemoryItem, ReviewLog
from app.presentation import present
from app.routers.items import get_owned_item
from app.scheduling import Rating, Scheduler, ScheduleState, ScheduleStatus, get_scheduler
from app.schemas import IntervalPreview, ItemOut, QueueEntry, QueueOut, ReviewIn, StatsOut

router = APIRouter(tags=["reviews"])


def _state_of(item: MemoryItem) -> ScheduleState:
    return ScheduleState(
        status=ScheduleStatus(item.fsrs_state),
        step=item.fsrs_step,
        stability=item.stability,
        difficulty=item.difficulty,
        due=item.due,
        last_review=item.last_review,
    )


def _apply_state(item: MemoryItem, state: ScheduleState) -> None:
    item.fsrs_state = int(state.status)
    item.fsrs_step = state.step
    item.stability = state.stability
    item.difficulty = state.difficulty
    item.due = state.due
    item.last_review = state.last_review


def _active_items(user_id: uuid.UUID):
    return select(MemoryItem).where(MemoryItem.user_id == user_id, MemoryItem.deleted_at.is_(None))


def _entry(item: MemoryItem, scheduler: Scheduler, now: datetime) -> QueueEntry:
    shown = present(item)
    previews = scheduler.preview(_state_of(item), now)
    return QueueEntry(
        item=ItemOut.from_item(item),
        kind=shown.kind,
        front=shown.front,
        back=shown.back,
        previews=IntervalPreview(**{r.name.lower(): due for r, due in previews.items()}),
    )


@router.get("/reviews/queue")
def review_queue(user: CurrentUser, db: Db, limit: int = Query(20, ge=1, le=100)) -> QueueOut:
    now = datetime.now(UTC)
    due_filter = MemoryItem.due <= now
    due_count = db.scalar(
        select(func.count()).select_from(_active_items(user.id).where(due_filter).subquery())
    )
    items = db.scalars(
        _active_items(user.id).where(due_filter).order_by(MemoryItem.due).limit(limit)
    )
    scheduler = get_scheduler(user.desired_retention)
    entries = [_entry(item, scheduler, now) for item in items]
    next_due = None
    if not entries:
        next_due = db.scalar(
            select(func.min(MemoryItem.due)).where(
                MemoryItem.user_id == user.id, MemoryItem.deleted_at.is_(None)
            )
        )
    return QueueOut(due_count=due_count or 0, entries=entries, next_due=next_due)


@router.post("/items/{item_id}/review")
def review_item(item_id: uuid.UUID, body: ReviewIn, user: CurrentUser, db: Db) -> ItemOut:
    now = datetime.now(UTC)
    item = get_owned_item(db, user, item_id)
    shown = present(item)
    outcome = get_scheduler(user.desired_retention).review(
        _state_of(item), Rating(body.rating), now, body.duration_ms
    )
    _apply_state(item, outcome.after)
    db.add(
        ReviewLog(
            user_id=user.id,
            memory_item_id=item.id,
            variant_id=shown.variant_id,
            shown_prompt=shown.front,
            rating=body.rating,
            reviewed_at=now,
            review_duration_ms=body.duration_ms,
            retrievability=outcome.retrievability,
            state_before=int(outcome.before.status),
            state_after=int(outcome.after.status),
            stability_before=outcome.before.stability,
            stability_after=outcome.after.stability,
            difficulty_before=outcome.before.difficulty,
            difficulty_after=outcome.after.difficulty,
            due_after=outcome.after.due,
            desired_retention=user.desired_retention,
        )
    )
    db.commit()
    db.refresh(item)
    return ItemOut.from_item(item)


@router.get("/stats")
def stats(user: CurrentUser, db: Db) -> StatsOut:
    now = datetime.now(UTC)
    # "Today" is the UTC day for now; per-user time zones come later.
    start_of_day = datetime.combine(now.date(), time.min, tzinfo=UTC)

    def count(query) -> int:
        return db.scalar(select(func.count()).select_from(query.subquery())) or 0

    return StatsOut(
        due_now=count(_active_items(user.id).where(MemoryItem.due <= now)),
        reviewed_today=count(
            select(ReviewLog.id).where(
                ReviewLog.user_id == user.id, ReviewLog.reviewed_at >= start_of_day
            )
        ),
        total_items=count(_active_items(user.id)),
    )
