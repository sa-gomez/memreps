from datetime import datetime

import fsrs

from app.scheduling.base import Rating, ReviewOutcome, ScheduleState, ScheduleStatus


def _to_card(state: ScheduleState) -> fsrs.Card:
    return fsrs.Card(
        card_id=0,  # unused: memreps tracks identity itself
        state=fsrs.State(int(state.status)),
        step=state.step,
        stability=state.stability,
        difficulty=state.difficulty,
        due=state.due,
        last_review=state.last_review,
    )


def _from_card(card: fsrs.Card) -> ScheduleState:
    return ScheduleState(
        status=ScheduleStatus(int(card.state)),
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        due=card.due,
        last_review=card.last_review,
    )


class FsrsScheduler:
    """FSRS (py-fsrs) with default parameters. See docs/adr/0005."""

    def __init__(self, desired_retention: float, enable_fuzzing: bool = True) -> None:
        self._scheduler = fsrs.Scheduler(
            desired_retention=desired_retention, enable_fuzzing=enable_fuzzing
        )

    def new_state(self, now: datetime) -> ScheduleState:
        return _from_card(fsrs.Card(card_id=0, due=now))

    def review(
        self,
        state: ScheduleState,
        rating: Rating,
        now: datetime,
        duration_ms: int | None = None,
    ) -> ReviewOutcome:
        card = _to_card(state)
        retrievability = (
            self._scheduler.get_card_retrievability(card, now) if state.last_review else None
        )
        new_card, _ = self._scheduler.review_card(
            card, fsrs.Rating(int(rating)), review_datetime=now, review_duration=duration_ms
        )
        return ReviewOutcome(
            before=state, after=_from_card(new_card), retrievability=retrievability
        )

    def preview(self, state: ScheduleState, now: datetime) -> dict[Rating, datetime]:
        return {rating: self.review(state, rating, now).after.due for rating in Rating}
