from app.config import settings
from app.scheduling.base import Rating, ReviewOutcome, Scheduler, ScheduleState, ScheduleStatus
from app.scheduling.fsrs_scheduler import FsrsScheduler

__all__ = [
    "Rating",
    "ReviewOutcome",
    "ScheduleState",
    "ScheduleStatus",
    "Scheduler",
    "get_scheduler",
]


def get_scheduler(desired_retention: float) -> Scheduler:
    return FsrsScheduler(desired_retention, enable_fuzzing=settings.fsrs_fuzzing)
