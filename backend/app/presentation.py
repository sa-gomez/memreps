"""Turns a MemoryItem (later: one of its variants) into what the user sees during review.

This is the single place that decides review text, so variant selection can be added here
without touching the review routes. See docs/adr/0004.
"""

import uuid
from dataclasses import dataclass
from typing import Literal

from app.models import MemoryItem


@dataclass(frozen=True)
class Presentation:
    # "recall": show front, user tries to remember, then reveal back.
    # "reread": show front (the content itself) as a note to reread; no back.
    kind: Literal["recall", "reread"]
    front: str
    back: str | None
    variant_id: uuid.UUID | None = None


def present(item: MemoryItem) -> Presentation:
    if item.prompt:
        return Presentation(kind="recall", front=item.prompt, back=item.content)
    return Presentation(kind="reread", front=item.content, back=None)
