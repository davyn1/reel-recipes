"""Shared API dependencies: a database session per request."""

import threading
from collections.abc import Iterator

from sqlalchemy import Engine, or_
from sqlalchemy.orm import Session

from app import models
from app.config import DB_PATH
from app.db import make_engine


_engine: Engine | None = None
_engine_lock = threading.Lock()


def get_engine() -> Engine:
    """Opened (and migrated) on first use, not at import, so tests never touch the real database.

    Once only, under a lock: a page's first requests arrive together, each in its own thread,
    and two Alembic migrations at once in one process crash (its context is module-global).
    """
    global _engine
    with _engine_lock:
        if _engine is None:
            _engine = make_engine(DB_PATH)
        return _engine


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session


# What browse, search and the recipe view show: recipes that never needed review, and approved
# ones. Pending and rejected recipes appear only in the review queue.
VISIBLE = or_(models.Recipe.review_status.is_(None), models.Recipe.review_status == "approved")
