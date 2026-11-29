"""Scheduler boundary. Routers depend on this module, never on `fsrs` directly."""

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
from typing import Protocol


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


class ScheduleStatus(IntEnum):
    LEARNING = 1
    REVIEW = 2
    RELEARNING = 3


@dataclass(frozen=True)
class ScheduleState:
    status: ScheduleStatus
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime
    last_review: datetime | None


@dataclass(frozen=True)
class ReviewOutcome:
    before: ScheduleState
    after: ScheduleState
    # Predicted probability of recall just before this review; None if never reviewed.
    retrievability: float | None


class Scheduler(Protocol):
    def new_state(self, now: datetime) -> ScheduleState:
        """Schedule for a brand-new item, due immediately."""
        ...

    def review(
        self,
        state: ScheduleState,
        rating: Rating,
        now: datetime,
        duration_ms: int | None = None,
    ) -> ReviewOutcome: ...

    def preview(self, state: ScheduleState, now: datetime) -> dict[Rating, datetime]:
        """The next due time for each rating, without saving anything."""
        ...
