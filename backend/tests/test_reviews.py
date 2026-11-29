from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.models import MemoryItem, ReviewLog
from tests.test_items import create


def test_new_item_is_due_and_good_review_schedules_it_later(client, user_headers, db):
    item = create(client, user_headers, prompt="Capital of Australia?")
    queue = client.get("/reviews/queue", headers=user_headers).json()
    assert queue["due_count"] == 1
    entry = queue["entries"][0]
    assert entry["kind"] == "recall"
    assert entry["front"] == "Capital of Australia?"
    assert entry["back"] == "The capital of Australia is Canberra"
    previews = {k: datetime.fromisoformat(v) for k, v in entry["previews"].items()}
    assert previews["again"] <= previews["hard"] <= previews["good"] <= previews["easy"]

    before = datetime.now(UTC)
    response = client.post(
        f"/items/{item['id']}/review", json={"rating": 3, "duration_ms": 4200}, headers=user_headers
    )
    assert response.status_code == 200
    assert datetime.fromisoformat(response.json()["due"]) > before

    queue = client.get("/reviews/queue", headers=user_headers).json()
    assert queue["due_count"] == 0 and queue["entries"] == []
    assert queue["next_due"] is not None

    logs = db.scalars(select(ReviewLog)).all()
    assert len(logs) == 1
    log = logs[0]
    assert log.variant_id is None
    assert log.shown_prompt == "Capital of Australia?"
    assert log.rating == 3 and log.review_duration_ms == 4200
    assert log.retrievability is None  # never reviewed before
    assert log.stability_after is not None and log.difficulty_after is not None
    assert log.desired_retention == 0.9


def test_item_without_prompt_is_presented_as_reread(client, user_headers):
    create(client, user_headers)
    entry = client.get("/reviews/queue", headers=user_headers).json()["entries"][0]
    assert entry["kind"] == "reread"
    assert entry["front"] == "The capital of Australia is Canberra"
    assert entry["back"] is None


def test_overdue_item_reappears_and_logs_retrievability(client, user_headers, db):
    item = create(client, user_headers)
    client.post(f"/items/{item['id']}/review", json={"rating": 3}, headers=user_headers)
    past = datetime.now(UTC) - timedelta(days=1)
    db.execute(update(MemoryItem).values(due=past, last_review=past - timedelta(days=2)))
    db.commit()
    assert client.get("/reviews/queue", headers=user_headers).json()["due_count"] == 1

    client.post(f"/items/{item['id']}/review", json={"rating": 3}, headers=user_headers)
    second = db.scalars(select(ReviewLog).order_by(ReviewLog.reviewed_at)).all()[-1]
    assert second.retrievability is not None and 0 < second.retrievability < 1


def test_deleted_item_leaves_queue_but_keeps_review_logs(client, user_headers, db):
    item = create(client, user_headers)
    client.post(f"/items/{item['id']}/review", json={"rating": 1}, headers=user_headers)
    client.delete(f"/items/{item['id']}", headers=user_headers)
    db.execute(update(MemoryItem).values(due=datetime.now(UTC) - timedelta(hours=1)))
    db.commit()
    assert client.get("/reviews/queue", headers=user_headers).json()["due_count"] == 0
    assert len(db.scalars(select(ReviewLog)).all()) == 1
    assert (
        client.post(
            f"/items/{item['id']}/review", json={"rating": 3}, headers=user_headers
        ).status_code
        == 404
    )


def test_invalid_rating_rejected(client, user_headers):
    item = create(client, user_headers)
    for rating in (0, 5, "good"):
        response = client.post(
            f"/items/{item['id']}/review", json={"rating": rating}, headers=user_headers
        )
        assert response.status_code == 422


def test_stats(client, user_headers):
    first = create(client, user_headers, content="one")
    create(client, user_headers, content="two")
    client.post(f"/items/{first['id']}/review", json={"rating": 3}, headers=user_headers)
    stats = client.get("/stats", headers=user_headers).json()
    assert stats == {"due_now": 1, "reviewed_today": 1, "total_items": 2}
