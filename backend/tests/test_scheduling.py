from datetime import UTC, datetime, timedelta

from app.models import MemoryItem
from app.presentation import present
from app.scheduling import Rating, ScheduleStatus
from app.scheduling.fsrs_scheduler import FsrsScheduler

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def graduated_state(scheduler: FsrsScheduler):
    """Rate Good until the item leaves learning, returning the state and the time it's due."""
    state = scheduler.new_state(NOW)
    now = NOW
    while state.status != ScheduleStatus.REVIEW:
        state = scheduler.review(state, Rating.GOOD, now).after
        now = state.due
    return state


def test_new_state_is_due_now_and_learning():
    state = FsrsScheduler(0.9, enable_fuzzing=False).new_state(NOW)
    assert state.status == ScheduleStatus.LEARNING
    assert state.due == NOW
    assert state.last_review is None


def test_again_is_shorter_than_good_once_graduated():
    scheduler = FsrsScheduler(0.9, enable_fuzzing=False)
    state = graduated_state(scheduler)
    previews = scheduler.preview(state, state.due)
    assert previews[Rating.AGAIN] < previews[Rating.HARD] < previews[Rating.GOOD]
    assert previews[Rating.GOOD] < previews[Rating.EASY]
    assert previews[Rating.GOOD] - state.due >= timedelta(days=1)


def test_again_sends_graduated_item_to_relearning():
    scheduler = FsrsScheduler(0.9, enable_fuzzing=False)
    state = graduated_state(scheduler)
    outcome = scheduler.review(state, Rating.AGAIN, state.due)
    assert outcome.after.status == ScheduleStatus.RELEARNING
    assert outcome.after.stability < state.stability
    assert outcome.retrievability is not None


def test_higher_retention_gives_shorter_intervals():
    low = FsrsScheduler(0.80, enable_fuzzing=False)
    high = FsrsScheduler(0.95, enable_fuzzing=False)
    state = graduated_state(low)
    at = state.due
    assert high.preview(state, at)[Rating.GOOD] < low.preview(state, at)[Rating.GOOD]


def test_preview_does_not_change_state():
    scheduler = FsrsScheduler(0.9, enable_fuzzing=False)
    state = scheduler.new_state(NOW)
    scheduler.preview(state, NOW)
    assert state == scheduler.new_state(NOW)


def test_presentation():
    with_prompt = MemoryItem(content="Canberra", prompt="Capital of Australia?")
    shown = present(with_prompt)
    assert (shown.kind, shown.front, shown.back, shown.variant_id) == (
        "recall",
        "Capital of Australia?",
        "Canberra",
        None,
    )
    shown = present(MemoryItem(content="Canberra", prompt=None))
    assert (shown.kind, shown.front, shown.back) == ("reread", "Canberra", None)
