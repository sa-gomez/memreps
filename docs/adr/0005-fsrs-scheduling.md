# 5. FSRS for scheduling, with default parameters first

- Status: Accepted
- Date: 2026-11-28

## Context

Options considered:

- **Fixed ladder** (for example Fibonacci intervals with user-set sequences): transparent, but intervals don't adapt to how hard each item is for the user. (Quadratic growth was rejected outright: memory stability grows roughly exponentially, so quadratic intervals end up too short.)
- **SM-2** (Anki's classic algorithm): adaptive, but prone to "ease hell", where repeatedly failed items stay stuck at short intervals.
- **FSRS** (Anki's current option): models each item's stability, difficulty and retrievability, schedules reviews when predicted recall falls to a target retention, and can fit its parameters to a user's own history. Benchmarks show fewer reviews than SM-2 for the same retention.

## Decision

- Use **FSRS** via the `fsrs` Python package (py-fsrs 6.x) with its **default parameters**, which are fitted to a large corpus of Anki reviews.
- Expose one user setting: **desired retention** (default 0.9, API range 0.70–0.99).
- Four ratings: Again / Hard / Good / Easy.
- **Log every review from day one** in `review_logs` (rating, timestamp, duration, plus retrievability and stability/difficulty before and after), so per-user parameter optimization and calibration checks are possible later.
- Hide FSRS behind the `Scheduler` protocol in `app/scheduling/base.py`; routers never import `fsrs`.

## Consequences

- Good scheduling with no user tuning.
- Users can't hand-set an interval sequence. Desired retention, and later per-deck retention and a manual "review on date X" override, cover most of that need.
- Per-user optimization (`fsrs[optimizer]`, which pulls in PyTorch) is deferred until users have hundreds of reviews.
- Fuzzing is on in production, so exact intervals vary slightly; tests turn it off.
